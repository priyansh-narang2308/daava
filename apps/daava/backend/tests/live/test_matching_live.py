"""Live: the four demo messages against local SIE (bge-m3 + Qwen3 reranker).

    ./start_sie_local.sh   (repo root), then: cd apps/daava && uv run pytest -m live_local -q
Five fictional messages are a smoke check, not an accuracy claim.
"""
import urllib.request
from pathlib import Path

import pytest

from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.matching.index import EntityIndex
from apps.daava.backend.matching.matcher import Outcome, decide

pytestmark = pytest.mark.live_local
DATA = Path(__file__).resolve().parents[3] / "data"


@pytest.fixture(scope="module")
def sku_index():
    try:
        urllib.request.urlopen("http://127.0.0.1:8090/v1/models", timeout=3)
    except OSError:
        pytest.skip("local SIE server not running")
    from apps.daava.backend.sie.client import SIE

    w = load_world(DATA)
    idx = EntityIndex([(k, t) for k, v in w.skus.items() for t in v.search_texts], SIE(), use_rerank=False)
    names = {k: v.name for k, v in w.skus.items()}
    return idx, names


@pytest.mark.parametrize("text,outcome,owner", [
    ("Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, "
     "winter scheme ka claim bana do.", Outcome.MATCH, "KF-CB-200"),
    ("गुप्ता जी की दुकान से बोल रहे हैं। बड़े वाले क्रंची बाइट्स की पैंतीस पेटी का स्कीम क्लेम डाल दीजिए।",
     Outcome.MATCH, "KF-CB-200"),
    ("Verma ji ka crunchy bites wala claim daal do, 40 peti.", Outcome.AMBIGUOUS, None),
    ("Please file the Kurkuri winter scheme claim for 50 cases of Crunchy Bites 75g, invoice attached.",
     Outcome.MATCH, "KF-CB-075"),
])
def test_demo_messages(sku_index, text, outcome, owner):
    idx, names = sku_index
    d = decide(idx, text, names=names)
    assert (d.outcome, d.owner) == (outcome, owner), d.reason
