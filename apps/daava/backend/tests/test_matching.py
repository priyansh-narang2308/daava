"""DAAVA-034/035/045/047/050: matching, extraction and abstention (offline, scripted vectors)."""
import numpy as np
import pytest

from apps.daava.backend.matching.extract import detect_language, find_quantities
from apps.daava.backend.matching.index import EntityIndex, word_windows
from apps.daava.backend.matching.matcher import Outcome, Policy, decide, resolve_choice
from apps.daava.backend.models.message import Language
from apps.daava.backend.sie.client import FakeSIE, Scored


class ScriptedSIE(FakeSIE):
    """Embeds by keyword so tests control similarity exactly."""

    AXES = ["crunchy", "bada", "chhota", "wafer", "sharma", "gupta"]

    def encode(self, texts, *, is_query=False):
        self._log("encode", len(texts))
        v = np.array([[1.0 if a in t.lower() else 0.0 for a in self.AXES] + [0.3] for t in texts], dtype=np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    def score(self, query, docs):
        self._log("score", len(docs))
        return [Scored(i, 5.0 - i) for i in range(len(docs))]  # agrees with input order (dense order)


ENTRIES = [("CB-200", "crunchy bites bada pack"), ("CB-075", "crunchy bites chhota pack"),
           ("CW-060", "choco wafer")]


@pytest.fixture
def idx():
    return EntityIndex(ENTRIES, ScriptedSIE())


def test_exact_alias_wins(idx):
    d = decide(idx, "Sharma ji, crunchy bites bada pack 60 peti")
    assert (d.outcome, d.owner) == (Outcome.MATCH, "CB-200") and "exact" in d.reason


def test_dense_match_on_decisive_phrase(idx):
    d = decide(idx, "woh bada crunchy wala 30 peti")
    assert (d.outcome, d.owner) == (Outcome.MATCH, "CB-200")


def test_ambiguous_when_phrase_fits_two(idx):
    # scripted vectors (similarity 0.72) test the tie logic, so thresholds are pinned here
    d = decide(idx, "Verma ji ka crunchy bites wala claim, 40 peti", Policy(min_sim=0.60, margin=0.06))
    assert d.outcome is Outcome.AMBIGUOUS and set(d.options) == {"CB-200", "CB-075"}


def test_no_match_below_similarity_floor(idx):
    d = decide(idx, "kal milte hain", Policy(min_sim=0.9))
    assert d.outcome is Outcome.NO_MATCH


def test_reranker_disagreement_forces_a_question():
    class Contrary(ScriptedSIE):
        def score(self, query, docs):
            return [Scored(i, float(i)) for i in range(len(docs))][::-1]  # reverses the dense order

    d = decide(EntityIndex(ENTRIES, Contrary()), "woh bada crunchy wala 30 peti", Policy(margin=0.0))
    assert d.outcome is Outcome.AMBIGUOUS and "disagree" in d.reason


def test_restrict_to_candidates(idx):
    d = decide(idx, "chhota crunchy", restrict_to=["CB-075", "CW-060"])
    assert d.owner == "CB-075"


def test_rerank_can_be_switched_off_for_ablation():
    sie = ScriptedSIE()
    EntityIndex(ENTRIES, sie, use_rerank=False).search("bada crunchy")
    assert all(c.job != "score" for c in sie.calls)


def test_word_windows_skip_filler():
    w = word_windows("Namaste bhaiya, crunchy bites bada pack 60 peti")
    assert "crunchy bites bada pack" in w and "namaste" not in [x.lower() for x in w] and "60" not in w


@pytest.mark.parametrize("text,cases", [
    ("crunchy bites bada pack 60 peti liya", [60]), ("बड़े वाले क्रंची बाइट्स की पैंतीस पेटी", [35]),
    ("40 peti", [40]), ("50 cases of Crunchy Bites 75g", [50]), ("1,800 cases", [1800]),
    ("६० पेटी", [60]), ("chalees peti aur bees peti", [40, 20]), ("kuch peti", []),
])
def test_quantities(text, cases):
    assert [q.cases for q in find_quantities(text)] == cases


@pytest.mark.parametrize("text,lang", [
    ("Namaste bhaiya, Sharma Kirana se. crunchy bites 60 peti liya tha", Language.HI_LATN),
    ("गुप्ता जी की दुकान से बोल रहे हैं", Language.HI_DEVA),
    ("Please file the claim for 50 cases, invoice attached.", Language.EN),
])
def test_language(text, lang):
    assert detect_language(text) is lang


@pytest.mark.parametrize("answer,expected", [
    ("200 wala", "KF-CB-200"), ("75g wala bhaiya", "KF-CB-075"), ("pehla", "KF-CB-200"),
    ("doosra wala", "KF-CB-075"), ("pata nahi", None), ("5 wala", None),
])
def test_resolve_choice(answer, expected):
    opts = {"KF-CB-200": "Crunchy Bites Biscuit 200 g", "KF-CB-075": "Crunchy Bites Biscuit 75 g"}
    assert resolve_choice(answer, opts) == expected
