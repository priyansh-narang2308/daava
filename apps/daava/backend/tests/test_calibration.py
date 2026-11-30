"""DAAVA-051/052: decision modes, the deterministic pack-size cue, and the calibration selection rule."""
from dataclasses import asdict
from pathlib import Path

import pytest

from apps.daava.backend.evals.matching import ABSTAIN, Features, grid, metrics, select
from apps.daava.backend.matching.index import Candidate
from apps.daava.backend.matching.matcher import Mode, Outcome, Policy, judge

NAMES = {"CB-200": "Crunchy Bites Biscuit 200 g", "CB-075": "Crunchy Bites Biscuit 75 g", "CW-060": "Choco Wafer 60 g"}


def tie(**over):
    """Both crunchy packs equally close on the decisive phrase."""
    return [Candidate("CB-200", 0.03, dense=0.82, at_window=0.82, bm25=1.0, **over),
            Candidate("CB-075", 0.03, dense=0.81, at_window=0.80, bm25=1.0),
            Candidate("CW-060", 0.01, dense=0.40, at_window=0.40)]


P = Policy(min_sim=0.6, margin=0.06)


@pytest.mark.parametrize("text,want", [
    ("40 cases crunchy bites, the small 75 g one", "CB-075"),
    ("verma ji, 200 wala crunchy bites 40 peti", "CB-200"),
    ("75 peti crunchy bites", None),            # a case count, not a pack size
    ("crunchy bites 60 cases", None),           # 60 is a count; must not pick the 60 g wafer
    ("crunchy bites, bill NTL/26-27/1200", None),  # invoice digits are not a pack size
])
def test_size_cue(text, want):
    d = judge(tie(), P, Mode.DENSE, text=text, names=NAMES)
    assert (d.owner if d.outcome is Outcome.MATCH else None) == want


def test_size_cue_off_without_names():
    assert judge(tie(), P, Mode.DENSE, text="the small 75 g one").outcome is Outcome.AMBIGUOUS


def test_modes():
    assert judge(tie(), P, Mode.EXACT).outcome is Outcome.NO_MATCH
    one = [Candidate("CB-200", 0, bm25=3.0), Candidate("CB-075", 0, bm25=1.0)]
    assert judge(one, Policy(bm25_ratio=0.5), Mode.BM25).owner == "CB-200"
    assert judge(one, Policy(bm25_ratio=0.8), Mode.BM25).outcome is Outcome.AMBIGUOUS
    clear = [Candidate("CB-200", 0, dense=0.9, at_window=0.9, rerank_logit=1.0),
             Candidate("CB-075", 0, dense=0.6, at_window=0.6, rerank_logit=5.0)]
    assert judge(clear, P, Mode.DENSE).owner == "CB-200"                       # reranker ignored
    assert judge(clear, P, Mode.DENSE_RERANK).outcome is Outcome.AMBIGUOUS     # reranker vetoes


def feat(i, gold, cands, text="x"):
    return Features(f"F{i}", text, "en", gold, [], [asdict(c) for c in cands], 0.0)


def test_metrics_and_selection_prefer_zero_wrong_then_conservative():
    feats = [feat(1, "CB-200", [Candidate("CB-200", 0, dense=0.9, at_window=0.9),
                                Candidate("CB-075", 0, dense=0.7, at_window=0.7)]),
             feat(2, ABSTAIN, tie())]
    curve = [(p, metrics(feats, p, Mode.DENSE)) for p in grid(Mode.DENSE)]
    chosen, m = select(curve)
    assert (m["wrong"], m["correct"]) == (0, 1)
    # F2 has a 0.02 gap, F1 a 0.2 gap and similarity 0.9 → the most conservative zero-wrong corner
    assert chosen.margin == 0.2 and chosen.min_sim == 0.8
    assert curve == [(p, metrics(feats, p, Mode.DENSE)) for p in grid(Mode.DENSE)]  # deterministic


def test_calibration_script_never_reads_test_split():
    src = (Path(__file__).resolve().parents[2] / "scripts" / "calibrate_abstention.py").read_text(encoding="utf-8")
    assert 'load_messages("dev")' in src and '"test"' not in src and "final_report" not in src
