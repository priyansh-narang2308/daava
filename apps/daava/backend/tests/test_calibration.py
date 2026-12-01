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


# ---------------------------------------------------------------- family names (2026-12-01)
def fam(dense_400, dense_150, at_400, at_150):
    return [Candidate("MM-400", 0, dense=dense_400, at_window=at_400, exact="masala munch"),
            Candidate("MM-150", 0, dense=dense_150, at_window=at_150, exact="masala munch"),
            Candidate("CB-200", 0, dense=0.3, at_window=0.3)]


def test_family_name_alone_asks_between_its_packs():
    d = judge(fam(0.80, 0.79, 0.80, 0.79), P, Mode.DENSE_RERANK)
    assert d.outcome is Outcome.AMBIGUOUS and set(d.options) == {"MM-400", "MM-150"}


def test_family_name_plus_clear_size_phrase_lets_bge_m3_pick():
    d = judge(fam(0.85, 0.70, 0.85, 0.70), P, Mode.DENSE)
    assert (d.outcome, d.owner) == (Outcome.MATCH, "MM-400") and d.reason.startswith("family alias")


def test_family_name_never_matches_in_exact_or_bm25_mode():
    assert judge(fam(0.85, 0.70, 0.85, 0.70), P, Mode.EXACT).outcome is Outcome.AMBIGUOUS
    assert judge(fam(0.85, 0.70, 0.85, 0.70), P, Mode.BM25).outcome is Outcome.AMBIGUOUS


def test_shared_alias_ignored_by_dense_but_used_for_exact():
    from apps.daava.backend.matching.index import EntityIndex
    from apps.daava.backend.sie.client import FakeSIE

    idx = EntityIndex([("A", "masala munch"), ("B", "masala munch"), ("B", "masala munch bada")], FakeSIE(),
                      use_rerank=False)
    assert idx.shared == {"masala munch"}
    by = {c.owner: c for c in idx.search("masala munch 20 peti")}
    assert by["A"].exact == by["B"].exact == "masala munch"
    assert by["A"].dense == 0.0 and by["B"].alias == "masala munch bada"


def test_catalogue_family_names_sit_on_every_pack():
    import csv

    rows = list(csv.DictReader(open(Path(__file__).resolve().parents[2] / "data" / "catalogs" / "skus.csv",
                                    encoding="utf-8")))
    owners = {}
    for r in rows:
        for a in r["aliases"].split("|"):
            owners.setdefault(a, set()).add(r["code"])
    assert owners["masala munch"] == owners["namkeen"] == {"KF-MM-150", "KF-MM-400"}
    assert owners["choco wafer"] == {"KF-CW-060", "KF-CW-120"}
