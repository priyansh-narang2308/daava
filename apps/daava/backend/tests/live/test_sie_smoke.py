"""Live checks against the self-hosted SIE server (DAAVA-030).

Skipped by default. Run with the server up (./start_sie_local.sh):
    cd apps/daava && uv run pytest -m live_local -q
Only models verified working locally on 2026-11-30 are asserted here.
"""
import urllib.request

import pytest

BASE = "http://127.0.0.1:8090"
pytestmark = pytest.mark.live_local


@pytest.fixture(scope="module")
def client():
    try:
        urllib.request.urlopen(f"{BASE}/v1/models", timeout=3)
    except OSError:
        pytest.skip("local SIE server not running on 127.0.0.1:8090")
    from sie_sdk import SIEClient

    return SIEClient(BASE, timeout_s=900, remote="forbid")


def test_encode_bge_m3_cross_script(client):
    from sie_sdk.types import Item

    r = client.encode("BAAI/bge-m3", [Item(id="a", text="60 peti Crunchy Bites"),
                                     Item(id="b", text="साठ पेटी क्रंची बाइट्स")], output_types=["dense"])
    assert len(r) == 2 and len(r[0]["dense"]) == 1024


def test_extract_gliner_multi_pii(client):
    from sie_sdk.types import Item

    r = client.extract("urchade/gliner_multi_pii-v1", Item(text="Ramesh Kumar, Sharma Traders Indore"),
                       labels=["person", "organization", "city"])
    assert r is not None


def test_score_qwen3_reranker_orders_relevant_first(client):
    from sie_sdk.types import Item

    docs = ["Crunchy Bites biscuit 200g", "Masala Oats 500g"]
    r = client.score("Qwen/Qwen3-Reranker-0.6B", query=Item(text="crunchy bites biscuit"),
                     items=[Item(id=str(i), text=t) for i, t in enumerate(docs)])
    ranked = sorted(r["scores"], key=lambda s: s["rank"])
    assert ranked[0]["item_id"] == "0"
    assert r["request"]["served_by"] == "local"


def test_transcribe_whisper_ogg_local():
    from pathlib import Path
    from apps.daava.backend.sie.client import SIE

    ogg = Path(__file__).resolve().parents[3] / "data" / "audio" / "case2_gupta_hindi.ogg"
    res = SIE().transcribe(ogg.read_bytes(), fmt="ogg", granularities=["segment"])
    assert res.text and "क्रंची बाइट्स" in res.text
    assert res.duration_ms and res.duration_ms > 0
    assert res.segments
