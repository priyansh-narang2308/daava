"""DAAVA-052: matching ablation on the FROZEN TEST split, run once after calibration.

    ./start_sie_local.sh                                   (repo root)
    cd apps/daava && uv run python evals/matching_ablation.py              # frozen test split
    cd apps/daava && uv run python evals/matching_ablation.py --holdout2   # blind-written holdout-2

Variants (thresholds for each come from the latest dev calibration file; nothing is
tuned here). All variants get the deterministic pack-size cue:
  exact                  verbatim alias only (no model)
  exact+bm25             + BM25 lexical margin (no model)              ← deterministic baseline
  exact+bge-m3           + GLiNER product spans + SIE bge-m3 span similarity
  exact+bge-m3+rerank    + SIE Qwen3-Reranker-0.6B veto (pipeline default before this run)

Per-row scoring uses kit.evals.ablation; the safety metrics (wrong confident
matches, coverage, abstention recall) are computed from its per-row output.
Decision rule (CLAUDE.md): a model stays only if it beats the variant without
it: fewer wrong matches, or equal wrong and more correct.
Writes evals/results/matching_ablation_test_<ts>.json and prints a markdown table.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(APP.parents[1]), str(APP.parents[1] / "starter_kit")]

from kit.evals import ablation, to_markdown  # noqa: E402

from apps.daava.backend.engine.pipeline import GLINER_LABELS  # noqa: E402
from apps.daava.backend.evals.dataset import MANIFEST, load_holdout, load_messages  # noqa: E402
from apps.daava.backend.evals.matching import ABSTAIN  # noqa: E402
from apps.daava.backend.matching.matcher import Mode, Outcome, Policy, decide  # noqa: E402


def score(pred, gold) -> dict:
    return {"correct": float(pred == gold),
            "wrong_match": float(pred != ABSTAIN and pred != gold),
            "abstained": float(pred == ABSTAIN)}


def summary(rows: list[dict]) -> dict:
    ans = [r for r in rows if r["expected"] != ABSTAIN]
    abst = [r for r in rows if r["expected"] == ABSTAIN]
    matched = [r for r in rows if r["pred"] not in (ABSTAIN, None)]
    correct = sum(r["pred"] == r["expected"] for r in ans)
    return {"n": len(rows), "answerable": len(ans), "must_abstain": len(abst), "correct": correct,
            "wrong": sum(r["pred"] != r["expected"] for r in matched), "errors": sum(bool(r["error"]) for r in rows),
            "coverage": round(correct / len(ans), 4) if ans else None,
            "precision": round(correct / len(matched), 4) if matched else 1.0,
            "abstain_recall": round(sum(r["pred"] == ABSTAIN for r in abst) / len(abst), 4) if abst else None}


def beats(a: dict, b: dict) -> bool:
    return a["wrong"] < b["wrong"] or (a["wrong"] == b["wrong"] and a["correct"] > b["correct"])


def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--holdout2", action="store_true", help="score holdout-2 instead of the test split")
    ap.add_argument("--holdout3", action="store_true", help="score holdout-3 instead of the test split")
    ap.add_argument("--holdout4", action="store_true", help="score holdout-4 instead of the test split")
    ap.add_argument("--posthoc", action="store_true",
                    help="this set was already scored before a change; label the result post-hoc (not held-out)")
    args = ap.parse_args(argv)
    split = "holdout4" if args.holdout4 else "holdout3" if args.holdout3 else "holdout2" if args.holdout2 else "test"
    tag = f"{split}_posthoc" if args.posthoc else split
    from apps.daava.backend.ingestion.world import load_world
    from apps.daava.backend.matching.index import EntityIndex
    from apps.daava.backend.sie.client import SIE

    cal_path = sorted(glob.glob(str(APP / "evals" / "results" / "calibration_dev_*.json")))[-1]
    cal = json.loads(Path(cal_path).read_text(encoding="utf-8"))["modes"]["with_size_cue"]
    policies = {m: Policy(**cal[m.value]["chosen"]) for m in Mode}

    msgs = (load_holdout(split, final_report=True) if split != "test"
            else load_messages("test", final_report=True))
    rows = [{"id": m["id"], "lang": m["language"], "input": m["text"], "expected": m["expect"]["sku_text"]}
            for m in msgs]
    world = load_world(APP / "data")
    names = {c: s.name for c, s in world.skus.items()}
    entries = [(c, t) for c, s in world.skus.items() for t in s.search_texts]
    sie = SIE()
    indexes = {Mode.EXACT: EntityIndex(entries, sie, use_dense=False, use_rerank=False),
               Mode.DENSE: EntityIndex(entries, sie, use_rerank=False),
               Mode.DENSE_RERANK: EntityIndex(entries, sie, use_rerank=True)}
    indexes[Mode.BM25] = indexes[Mode.EXACT]

    def variant(mode: Mode):
        def predict(text: str) -> str:
            spans = ([e.text for e in sie.extract(text, GLINER_LABELS) if e.label == "product"]
                     if mode in (Mode.DENSE, Mode.DENSE_RERANK) else None)
            d = decide(indexes[mode], text, policies[mode], extra_windows=spans, mode=mode, names=names)
            return d.owner if d.outcome is Outcome.MATCH else ABSTAIN
        return predict

    order = [Mode.EXACT, Mode.BM25, Mode.DENSE, Mode.DENSE_RERANK]
    reports = ablation(rows, {m.value: variant(m) for m in order}, score, save=False)
    table = {}
    for m, rep in zip(order, reports):
        langs = sorted({r["lang"] for r in rep["rows"]})
        table[m.value] = {"policy": cal[m.value]["chosen"], "overall": summary(rep["rows"]),
                          "by_language": {lg: summary([r for r in rep["rows"] if r["lang"] == lg]) for lg in langs},
                          "latency_ms": rep["latency_ms"], "usd_per_item": rep["usd_per_item"]}
    keep = {"bge-m3 (vs exact+bm25)": beats(table[Mode.DENSE.value]["overall"], table[Mode.BM25.value]["overall"]),
            "reranker (vs exact+bge-m3)": beats(table[Mode.DENSE_RERANK.value]["overall"],
                                                table[Mode.DENSE.value]["overall"])}
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    out = APP / "evals" / "results" / f"matching_ablation_{tag}_{dt.datetime.now():%Y%m%d_%H%M%S}.json"
    out.write_text(json.dumps({
        "note": (f"POST-HOC re-score of {split}: this set was scored before the change under test, so this is "
                 "NOT a held-out result." if args.posthoc else
                 f"FROZEN {split} set, scored once after dev calibration.") + " Fictional, small n: indicative only.",
        "split": split, "posthoc": args.posthoc, "n": len(rows),
        "messages_sha256": manifest["files"][f"{split}/messages.jsonl" if split != "test" else "messages/messages.jsonl"],
        "calibration_file": Path(cal_path).name, "backend": "local SIE 127.0.0.1:8090", "models": dict(sie.models),
        "variants": table, "model_beats_variant_without_it": keep,
        "rows": {rep["name"]: [{k: r[k] for k in ("id", "lang", "pred", "expected", "ms")} for r in rep["rows"]]
                 for rep in reports},
    }, ensure_ascii=False, indent=1, default=str), encoding="utf-8")

    print(to_markdown(reports))
    print("\n| variant | wrong | correct/answerable | abstain recall | " + " | ".join(
        sorted(table[Mode.EXACT.value]["by_language"])) + " (correct/answerable, wrong) |")
    for name, t in table.items():
        o = t["overall"]
        bl = " | ".join(f"{v['correct']}/{v['answerable']}, {v['wrong']}" for _, v in sorted(t["by_language"].items()))
        print(f"| {name} | {o['wrong']} | {o['correct']}/{o['answerable']} | {o['abstain_recall']} | {bl} |")
    print("\nkeep:", keep)
    print(f"wrote {out.relative_to(APP)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
