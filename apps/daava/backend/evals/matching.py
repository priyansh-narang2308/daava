"""Shared code for abstention calibration (DAAVA-051) and the matching ablation (DAAVA-052).

Gold is `expect.sku_text` from data/messages: what the message TEXT alone
supports (a SKU code), or "ABSTAIN" when Daava must not pick a SKU from text.
A prediction is the matcher's owner on MATCH, otherwise "ABSTAIN".

Metrics (per set of messages):
  answerable    gold is a SKU code
  must_abstain  gold is ABSTAIN
  correct       prediction == gold code (on answerable)
  wrong         a confident MATCH that is not the gold (incl. any MATCH where gold is ABSTAIN)
  coverage      correct / answerable
  precision     correct / confident matches (1.0 when nothing was matched)
  abstain_recall  must_abstain items left unmatched / must_abstain
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from typing import Iterable

from ..engine.pipeline import GLINER_LABELS
from ..matching.index import Candidate, EntityIndex
from ..matching.matcher import Mode, Outcome, Policy, judge

ABSTAIN = "ABSTAIN"


@dataclass
class Features:
    id: str
    text: str
    language: str
    gold: str
    options: list[str]
    candidates: list[dict]
    ms: float

    def cands(self) -> list[Candidate]:
        return [Candidate(**c) for c in self.candidates]


def features(rows: Iterable[dict], index: EntityIndex, sie) -> list[Features]:
    """Run perception once per message: GLiNER product spans + index search (exact, BM25, bge-m3, reranker)."""
    out = []
    for r in rows:
        t0 = time.perf_counter()
        spans = [e.text for e in sie.extract(r["text"], GLINER_LABELS) if e.label == "product"]
        cands = index.search(r["text"], extra_windows=spans)
        out.append(Features(r["id"], r["text"], r["language"], r["expect"]["sku_text"], r["expect"]["options"],
                            [asdict(c) for c in cands], round((time.perf_counter() - t0) * 1000, 1)))
    return out


def predict(f: Features, policy: Policy, mode: Mode, names: dict[str, str] | None = None) -> tuple[str, list[str]]:
    d = judge(f.cands(), policy, mode, text=f.text, names=names)
    return (d.owner if d.outcome is Outcome.MATCH else ABSTAIN), d.options


def metrics(feats: list[Features], policy: Policy, mode: Mode, names: dict[str, str] | None = None) -> dict:
    ans = [f for f in feats if f.gold != ABSTAIN]
    abst = [f for f in feats if f.gold == ABSTAIN]
    preds = {f.id: predict(f, policy, mode, names) for f in feats}
    correct = sum(preds[f.id][0] == f.gold for f in ans)
    matched = [f for f in feats if preds[f.id][0] != ABSTAIN]
    wrong = sum(preds[f.id][0] != f.gold for f in matched)
    asked_with_options = [f for f in abst if f.options and preds[f.id][0] == ABSTAIN]
    return {
        "n": len(feats), "answerable": len(ans), "must_abstain": len(abst),
        "correct": correct, "matched": len(matched), "wrong": wrong,
        "coverage": round(correct / len(ans), 4) if ans else None,
        "precision": round(correct / len(matched), 4) if matched else 1.0,
        "abstain_recall": round(sum(preds[f.id][0] == ABSTAIN for f in abst) / len(abst), 4) if abst else None,
        # when Daava asks, are the gold options among the ones it offers?
        "option_recall": (round(sum(set(f.options) <= set(preds[f.id][1]) for f in asked_with_options)
                                / len(asked_with_options), 4) if asked_with_options else None),
    }


def grid(mode: Mode) -> list[Policy]:
    if mode is Mode.BM25:
        return [Policy(bm25_ratio=round(r * 0.05, 2)) for r in range(0, 19)]
    if mode is Mode.EXACT:
        return [Policy()]
    return [Policy(min_sim=round(0.40 + i * 0.02, 2), margin=round(m * 0.005, 3))
            for i in range(21) for m in range(41)]


def select(curve: list[tuple[Policy, dict]]) -> tuple[Policy, dict]:
    """Selection rule, fixed before any results were seen (2026-12-01):

    1. fewest wrong confident matches (target 0: a wrong SKU means a wrong payout);
    2. then most correct matches (coverage);
    3. then the most conservative setting: largest margin, then largest min_sim,
       then largest bm25_ratio (keeps headroom for unseen phrasing).
    """
    return min(curve, key=lambda pm: (pm[1]["wrong"], -pm[1]["correct"],
                                      -pm[0].margin, -pm[0].min_sim, -pm[0].bm25_ratio))
