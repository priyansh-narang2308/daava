"""Evaluation harness. Judges trust numbers with a dataset size, a baseline and an ablation.

    rows = load_jsonl("evals/my_task.jsonl")             # [{"id", "input", "expected", "lang"?}]
    report = run_eval(rows, predict=my_fn, score=exact_match, name="rules")
    table = ablation(rows, {"rules": f1, "rules+gliner": f2}, score=field_f1)
    print(to_markdown(table))

Every report carries n, per-language breakdown, p50/p95 latency and total cost, and is
written to evals/results/<name>_<timestamp>.json so each claim has a reproducible artefact.
"""
from __future__ import annotations

import json
import math
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

from .config import ROOT
from .sie import CURRENT_TRACE
from .telemetry import Trace

RESULTS = ROOT / "evals" / "results"


def load_jsonl(path: str | Path) -> list[dict]:
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


# ------------------------------------------------------------------ scorers (return 0..1 or dict)
def exact_match(pred: Any, gold: Any) -> float:
    return float(pred == gold)


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    return {"p": p, "r": r, "f1": 2 * p * r / (p + r) if p + r else 0.0}


def set_f1(pred, gold) -> dict:
    """Multiset P/R/F1 over list values (e.g. extracted spans, normalised amounts)."""
    pc, gc = Counter(map(str, pred or [])), Counter(map(str, gold or []))
    tp = sum((pc & gc).values())
    return prf(tp, sum(pc.values()) - tp, sum(gc.values()) - tp) | {"tp": tp, "fp": sum(pc.values()) - tp, "fn": sum(gc.values()) - tp}


def field_f1(pred: dict, gold: dict) -> dict:
    """Per-field multiset F1; keeps tp/fp/fn so the run can micro-average."""
    return {k: set_f1((pred or {}).get(k), v) for k, v in gold.items()}


def recall_at(ranked: list, relevant: dict, k: int = 5) -> float:
    rel = {d for d, g in relevant.items() if g > 0}
    return len(rel & set(ranked[:k])) / len(rel) if rel else 0.0


def mrr(ranked: list, relevant: dict) -> float:
    return next((1 / i for i, d in enumerate(ranked, 1) if relevant.get(d, 0) > 0), 0.0)


def ndcg_at(ranked: list, relevant: dict, k: int = 5) -> float:
    dcg = sum((2 ** relevant.get(d, 0) - 1) / math.log2(i + 1) for i, d in enumerate(ranked[:k], 1))
    ideal = sorted(relevant.values(), reverse=True)[:k]
    idcg = sum((2 ** g - 1) / math.log2(i + 1) for i, g in enumerate(ideal, 1))
    return dcg / idcg if idcg else 0.0


def retrieval_scores(ranked: list, relevant: dict) -> dict:
    return {"ndcg@5": ndcg_at(ranked, relevant), "recall@5": recall_at(ranked, relevant), "mrr": mrr(ranked, relevant)}


# ------------------------------------------------------------------ runner
def _pct(xs: list[float], q: float) -> float:
    if not xs:
        return 0.0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def _aggregate(scores: list) -> dict:
    """Mean of floats; for dicts, micro-average P/R/F1 when tp/fp/fn exist, else mean per key."""
    if not scores:
        return {}
    if isinstance(scores[0], (int, float)):
        return {"score": statistics.fmean(scores)}
    out = {}
    keys = scores[0].keys()
    for k in keys:
        vals = [s[k] for s in scores if k in s]
        if isinstance(vals[0], dict) and "tp" in vals[0]:
            tp, fp, fn = (sum(v[x] for v in vals) for x in ("tp", "fp", "fn"))
            out[k] = prf(tp, fp, fn) | {"support": tp + fn}
        elif isinstance(vals[0], dict):
            out[k] = _aggregate(vals)
        else:
            out[k] = statistics.fmean(vals)
    return out


def run_eval(rows: list[dict], predict: Callable[[Any], Any], score: Callable[[Any, Any], Any], name: str,
             save: bool = True) -> dict:
    per, lat, cost, errors = [], [], 0.0, 0
    by_lang = defaultdict(list)
    for r in rows:
        tr = Trace(task=f"eval:{name}:{r.get('id')}")
        tok = CURRENT_TRACE.set(tr)
        t0 = time.perf_counter()
        try:
            pred, err = predict(r["input"]), None
        except Exception as e:  # noqa: BLE001
            pred, err = None, f"{type(e).__name__}: {e}"
            errors += 1
        finally:
            CURRENT_TRACE.reset(tok)
        ms = (time.perf_counter() - t0) * 1000
        s = score(pred, r["expected"])
        lat.append(ms)
        cost += tr.usd
        by_lang[r.get("lang", "all")].append(s)
        per.append({"id": r.get("id"), "lang": r.get("lang"), "pred": pred, "expected": r["expected"], "score": s,
                    "ms": round(ms, 1), "usd": tr.usd, "error": err})
    report = {"name": name, "n": len(rows), "errors": errors, "overall": _aggregate([p["score"] for p in per]),
              "by_lang": {k: _aggregate(v) | {"n": len(v)} for k, v in by_lang.items()} if len(by_lang) > 1 else {},
              "latency_ms": {"p50": round(_pct(lat, .5), 1), "p95": round(_pct(lat, .95), 1)},
              "usd_total": round(cost, 6), "usd_per_item": round(cost / max(1, len(rows)), 8),
              "caveat": f"n={len(rows)}; small fictional sets show direction, not general validity.", "rows": per}
    if save:
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / f"{name}_{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return report


def ablation(rows: list[dict], variants: dict[str, Callable], score: Callable, save: bool = True) -> list[dict]:
    """Run each variant on the same rows. The first variant is the baseline."""
    return [run_eval(rows, fn, score, name, save=save) for name, fn in variants.items()]


def _headline(overall: dict) -> dict[str, float]:
    flat = {}
    for k, v in overall.items():
        if isinstance(v, dict):
            if "f1" in v:
                flat[f"{k}.f1"] = v["f1"]
            else:
                flat.update({f"{k}.{kk}": vv for kk, vv in v.items() if isinstance(vv, float)})
        elif isinstance(v, float):
            flat[k] = v
    return flat


def to_markdown(reports: list[dict]) -> str:
    cols = list(dict.fromkeys(c for r in reports for c in _headline(r["overall"])))
    head = "| variant | n | " + " | ".join(cols) + " | p50 ms | p95 ms | $/item |"
    sep = "|" + "---|" * (len(cols) + 5)
    lines = [head, sep]
    for r in reports:
        h = _headline(r["overall"])
        lines.append(f"| {r['name']} | {r['n']} | " + " | ".join(f"{h[c]:.3f}" if c in h else "—" for c in cols)
                     + f" | {r['latency_ms']['p50']} | {r['latency_ms']['p95']} | {r['usd_per_item']:.6f} |")
    return "\n".join(lines)


def pairwise_f1(pred_groups: list[list], gold_labels: dict) -> dict:
    """Clustering quality: P/R/F1 over item pairs placed in the same group (gold_labels: item -> label)."""
    pred_same = {frozenset((a, b)) for g in pred_groups for i, a in enumerate(g) for b in g[i + 1:]}
    items = list(gold_labels)
    gold_same = {frozenset((a, b)) for i, a in enumerate(items) for b in items[i + 1:] if gold_labels[a] == gold_labels[b]}
    tp = len(pred_same & gold_same)
    return prf(tp, len(pred_same) - tp, len(gold_same) - tp)
