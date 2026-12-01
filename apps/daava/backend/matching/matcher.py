"""Match decisions with abstention (DAAVA-047, DAAVA-048, DAAVA-050).

The matcher never guesses. It returns MATCH only when one of these holds:
* exactly one owner has the longest verbatim alias in the message; or
* bge-m3 places the top candidate clearly above the rest *on the same decisive
  phrase* (margin ≥ `margin`), the similarity is high enough (≥ `min_sim`),
  and the reranker, when used, agrees on the top candidate.
Otherwise it returns AMBIGUOUS (with the tied candidates, so the agent can ask)
or NO_MATCH.

`min_sim` and `margin` were calibrated on the DEV split (25 fictional messages,
scripts/calibrate_abstention.py, evals/results/calibration_dev_20261201_030232.json)
with a selection rule fixed in advance: fewest wrong matches, then most correct,
then the most conservative setting. On dev the zero-wrong plateau spans min_sim
0.68-0.78 and margin 0.045-0.095; the rule picks its conservative corner, so
unseen phrasing is more likely to cause a question than a wrong payout.
Small n: indicative, not general. Held-out results: DAAVA-052.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

from ..models.erp import normalise_alias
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


class Mode(str, Enum):
    """Which signals may decide a match (DAAVA-052 ablation variants)."""
    EXACT = "exact"                  # verbatim alias only (deterministic baseline)
    BM25 = "exact+bm25"              # + lexical BM25 with a ratio margin
    DENSE = "exact+bge-m3"           # + SIE bge-m3 span similarity
    DENSE_RERANK = "exact+bge-m3+rerank"   # + SIE Qwen3 reranker veto (the pipeline default)


@dataclass
class Policy:
    min_sim: float = 0.78          # calibrated on dev (DAAVA-051), see module docstring
    margin: float = 0.145          # calibrated on dev (calibration_dev_20261201_181624.json)
    option_band: float = 0.10      # candidates within this of the top are offered as options
    bm25_ratio: float = 0.30       # BM25 mode only: (top - second) / top must reach this
    family_min_sim: float = 0.70   # isolated 2-pack family floor (never drops below generic nouns)


def decide(index: EntityIndex, text: str, policy: Policy = Policy(), extra_windows: list[str] | None = None,
           restrict_to: list[str] | None = None, mode: Mode | None = None,
           names: dict[str, str] | None = None) -> Decision:
    if mode is None:
        mode = (Mode.EXACT if index.vecs is None
                else Mode.DENSE_RERANK if index.use_rerank else Mode.DENSE)
    cands = index.search(text, extra_windows=extra_windows)
    if restrict_to is not None:
        cands = [c for c in cands if c.owner in restrict_to]
    return judge(cands, policy, mode, text=text, names=names)


def judge(cands: list[Candidate], policy: Policy, mode: Mode = Mode.DENSE_RERANK, *, text: str = "",
          names: dict[str, str] | None = None) -> Decision:
    """The decision rule alone, on already-computed candidates (lets calibration replay it offline).

    `names` ({owner: display name}) enables deterministic size resolution when models leave
    candidates tied: first an explicit pack weight ("75 g", "200 wala"), then an unambiguous
    relative size cue ("bada/larger/family pack" vs "chhota/smaller") restricted to a
    same-stem two-pack family. Case counts are removed first so "75 peti" is never a pack size.
    """
    d = _judge(cands, policy, mode)
    if d.outcome is Outcome.AMBIGUOUS and names and len(d.options) > 1:
        cleaned = _without_quantities(text)
        opts = {o: names[o] for o in d.options if o in names}
        hit = resolve_choice(cleaned, opts, ordinals=False)
        if hit:
            return Decision(Outcome.MATCH, hit, cands, f"pack size in message picks {hit} ({d.reason})")
        hit = resolve_size_word(cleaned, opts)
        if hit:
            return Decision(Outcome.MATCH, hit, cands, f"size cue in message picks {hit} ({d.reason})")
    return d


def _without_quantities(text: str) -> str:
    from .extract import find_quantities

    for q in find_quantities(text):
        text = text.replace(q.quote, " ")
    return text


def _judge(cands: list[Candidate], policy: Policy, mode: Mode) -> Decision:
    if not cands:
        return Decision(Outcome.NO_MATCH, None, [], "no candidates")

    exact = [c for c in cands if c.exact]
    if exact:
        longest = max(len(c.exact) for c in exact)
        best = [c for c in exact if len(c.exact) == longest]
        if len(best) == 1:
            return Decision(Outcome.MATCH, best[0].owner, cands, f"exact alias '{best[0].exact}'")
        # A family name ("masala munch") narrows to its packs; bge-m3 may then pick the pack from the
        # size phrase, under the same thresholds, else Daava asks.
        tied = [c.owner for c in best]
        if mode in (Mode.DENSE, Mode.DENSE_RERANK):
            sub = _judge_dense([c for c in cands if c.owner in tied], policy, mode)
            if sub.outcome is Outcome.MATCH:
                return Decision(Outcome.MATCH, sub.owner, cands, f"family alias '{best[0].exact}'; {sub.reason}")
        return Decision(Outcome.AMBIGUOUS, None, cands, f"'{best[0].exact}' names several packs", options=tied)

    if mode is Mode.EXACT:
        return Decision(Outcome.NO_MATCH, None, cands, "no exact alias (exact-only mode)")
    if mode is Mode.BM25:
        by_bm = sorted(cands, key=lambda c: -c.bm25)
        top, second = by_bm[0].bm25, (by_bm[1].bm25 if len(by_bm) > 1 else 0.0)
        if top <= 0:
            return Decision(Outcome.NO_MATCH, None, cands, "no lexical overlap")
        ratio = (top - second) / top
        if ratio < policy.bm25_ratio:
            near = [c.owner for c in by_bm if c.bm25 > 0 and (top - c.bm25) / top < policy.bm25_ratio]
            return Decision(Outcome.AMBIGUOUS, None, cands, f"BM25 margin {ratio:.3f} < {policy.bm25_ratio}",
                            options=near)
        return Decision(Outcome.MATCH, by_bm[0].owner, cands, f"BM25 margin {ratio:.3f}")
    return _judge_dense(cands, policy, mode)


def _judge_dense(cands: list[Candidate], policy: Policy, mode: Mode) -> Decision:
    if all(c.dense == 0.0 for c in cands):
        return Decision(Outcome.NO_MATCH, None, cands, "no exact alias and dense matching is off")

    by_dense = sorted(cands, key=lambda c: -c.dense)
    lead = by_dense[0]
    if lead.dense < policy.min_sim:
        if len(by_dense) >= 2 and lead.dense >= policy.family_min_sim:
            by_win = sorted(cands, key=lambda c: -c.at_window)
            third_at = by_win[2].at_window if len(by_win) > 2 else 0.0
            if (
                by_win[1].at_window >= policy.family_min_sim - 0.05
                and by_win[1].at_window - third_at >= policy.margin
            ):
                return Decision(
                    Outcome.AMBIGUOUS,
                    None,
                    cands,
                    f"isolated 2-pack band ({lead.dense:.3f} < {policy.min_sim}, 3rd {third_at:.3f})",
                    options=[by_win[0].owner, by_win[1].owner],
                )
        return Decision(Outcome.NO_MATCH, None, cands, f"best similarity {lead.dense:.3f} < {policy.min_sim}")
    others = [c.at_window for c in cands if c.owner != lead.owner]
    gap = lead.at_window - max(others, default=0.0)
    near = [c.owner for c in sorted(cands, key=lambda c: -c.at_window)
            if lead.at_window - c.at_window <= policy.option_band]
    if gap < policy.margin:
        return Decision(Outcome.AMBIGUOUS, None, cands,
                        f"'{lead.window}' fits several entries (margin {gap:.3f} < {policy.margin})", options=near)
    reranked = [c for c in cands if c.rerank_logit is not None] if mode is Mode.DENSE_RERANK else []
    if reranked:
        rr_top = max(reranked, key=lambda c: c.rerank_logit)
        if rr_top.owner != lead.owner:
            return Decision(Outcome.AMBIGUOUS, None, cands,
                            f"embedding and reranker disagree ({lead.owner} vs {rr_top.owner})",
                            options=list(dict.fromkeys([lead.owner, rr_top.owner])))
    return Decision(Outcome.MATCH, lead.owner, cands, f"'{lead.window}' ≈ '{lead.alias}' (margin {gap:.3f})")


_NUM = re.compile(r"\d+")
_STEM_TAIL = re.compile(r"\s+\d+(?:\.\d+)?\s*(?:g|gm|gms|grams?|kg|ml|l)?\b.*$", re.IGNORECASE)
_POLITE_KIN = re.compile(
    r"(?:\b(?:bada|bade|badi|chhota|chhote|chhoti)\s+bhaiya?\b|(?:बड़ा|बड़े|छोटा|छोटे)\s+(?:भाई|भैया))",
    re.IGNORECASE,
)
ORDINALS = {"pehla": 0, "pahla": 0, "first": 0, "1st": 0, "पहला": 0, "doosra": 1, "dusra": 1, "second": 1,
            "2nd": 1, "दूसरा": 1}
BIG_SIZE_WORDS = frozenset({
    "big", "bigger", "large", "larger", "max", "maxi", "jumbo",
    "bada", "badi", "bade", "badka",
    "बड़ा", "बड़े", "बड़ी", "मोटा", "मोटे",
})
SMALL_SIZE_WORDS = frozenset({
    "small", "smaller", "mini", "compact",
    "chhota", "chhoti", "chhote", "chota", "choti", "chote",
    "छोटा", "छोटे", "छोटी",
})
BIG_SIZE_PHRASES = ("family pack", "family size", "family-size", "value pack", "फैमिली पैक", "फैमिली साइज")
SMALL_SIZE_PHRASES = ("regular pack", "regular size", "normal pack", "normal size", "रेगुलर पैक")


def resolve_size_word(answer: str, options: dict[str, str]) -> str | None:
    """Resolve an unambiguous big/small size cue across a two-pack same-stem family."""
    if len(options) != 2:
        return None
    parsed: list[tuple[str, str, int]] = []
    for owner, name in options.items():
        nums = [int(x) for x in _NUM.findall(name)]
        stem = _STEM_TAIL.sub("", normalise_alias(name)).strip()
        if len(nums) != 1 or not stem:
            return None
        parsed.append((owner, stem, nums[0]))
    if parsed[0][1] != parsed[1][1] or parsed[0][2] == parsed[1][2]:
        return None

    low = _POLITE_KIN.sub(" ", normalise_alias(answer))
    words = set(re.findall(r"[\wऀ-ॿ]+", low))
    has_big = bool(words & BIG_SIZE_WORDS) or any(p in low for p in BIG_SIZE_PHRASES)
    has_small = bool(words & SMALL_SIZE_WORDS) or any(p in low for p in SMALL_SIZE_PHRASES)
    if has_big == has_small:  # neither present, or contradictory cues -> abstain
        return None
    target = max(parsed, key=lambda x: x[2]) if has_big else min(parsed, key=lambda x: x[2])
    return target[0]


def resolve_choice(answer: str, options: dict[str, str], ordinals: bool = True) -> str | None:
    """Pick one of `options` ({owner: display name}) from a short answer like '200 wala'.

    Deterministic: a number that appears in exactly one option's name, or an ordinal.
    Returns None when the answer does not settle it (the agent asks again).
    """
    nums = set(_NUM.findall(answer))
    if nums:
        hits = [o for o, name in options.items() if nums & set(_NUM.findall(name))]
        if len(hits) == 1:
            return hits[0]
    if not ordinals:
        return None
    words = set(re.findall(r"[\wऀ-ॿ]+", answer.lower()))
    for w, i in ORDINALS.items():
        if w in words and i < len(options):
            return list(options)[i]
    return None
