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
