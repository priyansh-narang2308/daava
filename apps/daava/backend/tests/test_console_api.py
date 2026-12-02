"""DAAVA-067/068/069: Frontend serving, claims console API, approval/rejection gates."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from fastapi.testclient import TestClient

from apps.daava.backend.api.app import build_app
from apps.daava.backend.api.demo import LocalFixtureMedia
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.messaging.outbox import DryRunOutbox
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"
SECRET = "console-test-secret"
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)


def _client(*, env_name: str = "development") -> tuple[TestClient, Daava]:
    world = load_world(DATA)
    daava = Daava(world, FakeSIE(), outbox=DryRunOutbox(), media=LocalFixtureMedia(DATA))
    return TestClient(build_app(daava, SECRET, clock=lambda: NOW, env_name=env_name)), daava


def test_console_html_loads_without_hardcoded_demo_claims():
    client, _ = _client()
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    html = r.text
    assert "Daava" in html
    assert "NTL/26/27" not in html
    assert "45,000" not in html


def test_meta_omits_phones_outside_development():
    dev_client, _ = _client(env_name="development")
    prod_client, _ = _client(env_name="production")

    dev_meta = dev_client.get("/meta").json()
    assert dev_meta["demo_controls_enabled"] is True
    assert dev_meta["live_send_enabled"] is False
    assert dev_meta["parties"][0]["phone"]

    prod_meta = prod_client.get("/meta").json()
    assert prod_meta["demo_controls_enabled"] is False
    assert all(p["phone"] is None for p in prod_meta["parties"])


def test_approval_and_rejection_gates_and_transitions():
    client, daava = _client()

    # High-value Case 5 ledger run -> locked in PENDING_APPROVAL until human approves
    d = client.post("/runs/distributor", json={"party_id": "R-05", "sku": "KF-CB-200"}).json()
    cid = d["claim_id"]
    assert d["status"] == "PENDING_APPROVAL" and d["approval_level"] == "SENIOR"
    assert daava.outbox.sent == []

    claims_list = client.get("/claims").json()
    assert len(claims_list) == 1
    assert claims_list[0]["party_name"] == "Jain Super Bazaar"
    assert claims_list[0]["approval_level"] == "SENIOR"

    detail = client.get(f"/claims/{cid}").json()
    assert detail["trace"]["claim_id"] == cid
    assert len(detail["history"]) == 1

    # Approve locks terminal human record with timestamp + ref and prevents repeat actions
    apr = client.post(f"/claims/{cid}/approve", json={"approver_id": "sr-1", "approval_id": "APR-0001"})
    assert apr.status_code == 200 and apr.json()["status"] == "APPROVED"

    detail_after = client.get(f"/claims/{cid}").json()
    assert detail_after["approval"]["approver"] == "sr-1"
    assert detail_after["approval"]["at"] == NOW.isoformat()
    assert len(detail_after["outbox"]) == 1
    assert client.post(f"/claims/{cid}/approve", json={"approver_id": "sr-1", "approval_id": "APR-2"}).status_code == 409
    assert client.post(f"/claims/{cid}/reject", json={"approver_id": "sr-1", "reason": "late"}).status_code == 409


def test_reject_claim_with_reason_and_empty_reason_validation():
    client, _ = _client()
    r = client.post(
        "/demo/message",
        json={
            "sender_phone": "919800000104",
            "format": "pdf",
            "text": "Please file 50 cases of Crunchy Bites 75g, invoice attached.",
        },
    ).json()["results"][0]
    assert r["status"] == "ON_HOLD"
    cid = r["claim_id"]

    # Blank reason must fail cleanly
    assert client.post(f"/claims/{cid}/reject", json={"approver_id": "acc-1", "reason": "   "}).status_code in (409, 422)
    assert client.post(f"/claims/{cid}/reject", json={"approver_id": "acc-1", "reason": ""}).status_code == 422

    # Valid rejection records reason + approver + dry-run notice, then blocks repeat reject/approve
    ok = client.post(f"/claims/{cid}/reject", json={"approver_id": "acc-1", "reason": "Expired circular date"})
    assert ok.status_code == 200 and ok.json()["status"] == "REJECTED"
    detail = client.get(f"/claims/{cid}").json()
    assert detail["rejection"]["approver"] == "acc-1"
    assert detail["rejection"]["reason"] == "Expired circular date"
    assert detail["history"][-1]["to_status"] == "REJECTED"
    assert client.post(f"/claims/{cid}/reject", json={"approver_id": "acc-1", "reason": "again"}).status_code == 409


def test_console_html_exposes_workbench_and_upload_endpoints():
    client, _ = _client()
    html = client.get("/").text
    for needle in ("btnWorkbench", "/circulars/extract", "/ledger/import", "/claims/ocr", "/agent/plan"):
        assert needle in html
