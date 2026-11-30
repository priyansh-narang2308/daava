"""Match decisions with abstention (DAAVA-047, DAAVA-048, DAAVA-050).

The matcher never guesses. It returns MATCH only when one of these holds:
* exactly one owner has the longest verbatim alias in the message; or
* bge-m3 places the top candidate clearly above the rest *on the same decisive
  phrase* (margin ≥ `margin`), the similarity is high enough (≥ `min_sim`),
  and the reranker, when used, agrees on the top candidate.
Otherwise it returns AMBIGUOUS (with the tied candidates, so the agent can ask)
or NO_MATCH.

`min_sim` and `margin` are PROVISIONAL: chosen from 5 fictional demo messages on
2026-12-01 (case 2 margin 0.098 must match, case 3 margin 0.032 must ask).
That is far too little data to call them calibrated; DAAVA-051 calibrates them
on a held-out split.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

from .index import Candidate, EntityIndex


class Outcome(str, Enum):
    MATCH = "MATCH"
    AMBIGUOUS = "AMBIGUOUS"
    NO_MATCH = "NO_MATCH"


@dataclass
class Decision:
    outcome: Outcome
    owner: str | None
    candidates: list[Candidate]
    reason: str
    options: list[str] = field(default_factory=list)   # owners to ask about when AMBIGUOUS

    @property
    def top(self) -> Candidate | None:
        return self.candidates[0] if self.candidates else None


@dataclass
class Policy:
    min_sim: float = 0.60     # provisional, see module docstring
    margin: float = 0.06      # provisional
    option_band: float = 0.10  # candidates within this of the top are offered as options


def decide(index: EntityIndex, text: str, policy: Policy = Policy(), extra_windows: list[str] | None = None,
           restrict_to: list[str] | None = None) -> Decision:
    cands = index.search(text, extra_windows=extra_windows)
    if restrict_to is not None:
        cands = [c for c in cands if c.owner in restrict_to]
    if not cands:
        return Decision(Outcome.NO_MATCH, None, [], "no candidates")
    top = cands[0]

    exact = [c for c in cands if c.exact]
    if exact:
        longest = max(len(c.exact) for c in exact)
        best = [c for c in exact if len(c.exact) == longest]
        if len(best) == 1:
            return Decision(Outcome.MATCH, best[0].owner, cands, f"exact alias '{best[0].exact}'")
        return Decision(Outcome.AMBIGUOUS, None, cands, "same alias names several entries",
                        options=[c.owner for c in best])

    if index.vecs is None:
        return Decision(Outcome.NO_MATCH, None, cands, "no exact alias and dense matching is off")

    by_dense = sorted(cands, key=lambda c: -c.dense)
    lead = by_dense[0]
    if lead.dense < policy.min_sim:
        return Decision(Outcome.NO_MATCH, None, cands, f"best similarity {lead.dense:.3f} < {policy.min_sim}")
    others = [c.at_window for c in cands if c.owner != lead.owner]
    gap = lead.at_window - max(others, default=0.0)
    near = [c.owner for c in sorted(cands, key=lambda c: -c.at_window)
            if lead.at_window - c.at_window <= policy.option_band]
    if gap < policy.margin:
        return Decision(Outcome.AMBIGUOUS, None, cands,
                        f"'{lead.window}' fits several entries (margin {gap:.3f} < {policy.margin})", options=near)
    reranked = [c for c in cands if c.rerank_logit is not None]
    if reranked:
        rr_top = max(reranked, key=lambda c: c.rerank_logit)
        if rr_top.owner != lead.owner:
            return Decision(Outcome.AMBIGUOUS, None, cands,
                            f"embedding and reranker disagree ({lead.owner} vs {rr_top.owner})",
                            options=list(dict.fromkeys([lead.owner, rr_top.owner])))
    return Decision(Outcome.MATCH, lead.owner, cands, f"'{lead.window}' ≈ '{lead.alias}' (margin {gap:.3f})")


_NUM = re.compile(r"\d+")
ORDINALS = {"pehla": 0, "pahla": 0, "first": 0, "1st": 0, "पहला": 0, "doosra": 1, "dusra": 1, "second": 1,
            "2nd": 1, "दूसरा": 1}


def resolve_choice(answer: str, options: dict[str, str]) -> str | None:
    """Pick one of `options` ({owner: display name}) from a short answer like '200 wala'.

    Deterministic: a number that appears in exactly one option's name, or an ordinal.
    Returns None when the answer does not settle it (the agent asks again).
    """
    nums = set(_NUM.findall(answer))
    if nums:
        hits = [o for o, name in options.items() if nums & set(_NUM.findall(name))]
        if len(hits) == 1:
            return hits[0]
    words = set(re.findall(r"[\wऀ-ॿ]+", answer.lower()))
    for w, i in ORDINALS.items():
        if w in words and i < len(options):
            return list(options)[i]
    return None
