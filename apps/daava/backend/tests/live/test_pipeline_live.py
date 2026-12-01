"""Live: the full vertical slice (signed Kapso webhook → local SIE → rules → guarded dry-run reply).

    ./start_sie_local.sh   (repo root), then: cd apps/daava && uv run pytest -m live_local -q
Five fictional cases are a smoke check of the wiring, not an accuracy claim.
"""
import sys
import urllib.request
from pathlib import Path

import pytest

pytestmark = pytest.mark.live_local
APP = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def run():
    try:
        urllib.request.urlopen("http://127.0.0.1:8090/v1/models", timeout=3)
    except OSError:
        pytest.skip("local SIE server not running")
    sys.path.insert(0, str(APP / "scripts"))
    import demo_vertical_slice as demo
    from fastapi.testclient import TestClient

    from apps.daava.backend.api.app import build_app
    from apps.daava.backend.engine.pipeline import Daava
    from apps.daava.backend.ingestion.world import load_world
    from apps.daava.backend.messaging.outbox import DryRunOutbox
    from apps.daava.backend.sie.client import SIE

    sie = SIE()
    daava = Daava(load_world(APP / "data"), sie, outbox=DryRunOutbox(), media=demo.FixtureMedia())
    client = TestClient(build_app(daava, demo.SECRET, clock=lambda: demo.NOW))
    res = [demo.post(client, demo.body_for(i, *c[1:]), key=f"live-{i}")["results"][0]
           for i, c in enumerate(demo.CASES, 1)]
    return client, daava, sie, res


def dossier(client, r):
    return client.get(f"/claims/{r['claim_id']}").json()


def test_case1_hinglish(run):
    client, _, _, res = run
    assert res[0]["status"] == "PENDING_APPROVAL" and dossier(client, res[0])["amount"] == "1200.00"


def test_case2_devanagari_voice_matched_by_bge_m3(run):
    client, _, _, res = run
    d = dossier(client, res[1])
    assert res[1]["status"] == "PENDING_APPROVAL" and d["amount"] == "525.00"
    assert d["sku"]["code"] == "KF-CB-200" and d["sku"]["match"]["candidates"][0]["bge_m3_cosine"] is not None


def test_case3_asks_then_resolves(run):
    client, _, _, res = run
    assert res[2]["status"] == "NEEDS_CLARIFICATION" and "₹" not in res[2]["reply"]
    assert res[3]["status"] == "PENDING_APPROVAL" and dossier(client, res[3])["amount"] == "600.00"


def test_case4_pdf_out_of_window_held(run):
    client, _, _, res = run
    d = dossier(client, res[4])
    assert res[4]["status"] == "ON_HOLD" and (d["amount"], d["held_amount"]) == ("0", "1000.00")


def test_every_sie_call_was_served_locally(run):
    _, _, sie, _ = run
    assert sie.calls and all(c.served_by == "local" and c.ok for c in sie.calls)
    assert {c.job for c in sie.calls} >= {"encode", "score", "extract", "guard"}
