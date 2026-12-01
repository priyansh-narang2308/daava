"""DAAVA-015: SQLite round-trip persistence across simulated restarts."""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
from pathlib import Path

from fastapi.testclient import TestClient

from kit.mocks import fake_kapso_event

from apps.daava.backend.api.app import build_app
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.matching import matcher
from apps.daava.backend.messaging.outbox import DryRunOutbox
from apps.daava.backend.sie.client import FakeSIE
from apps.daava.backend.store.db import DaavaStore, parse_sqlite_url

DATA = Path(__file__).resolve().parents[2] / "data"
SECRET = "store-test-secret"
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)
CASE1 = (
    "Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, "
    "winter scheme ka claim bana do."
)


def _post(client: TestClient, payload: dict, key: str):
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    sig = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    return client.post(
        "/webhooks/kapso",
        content=raw,
        headers={"X-Webhook-Signature": sig, "X-Idempotency-Key": key},
    )


def test_parse_sqlite_url_handles_paths_and_schemes(tmp_path: Path):
    db = tmp_path / "daava.db"
    assert parse_sqlite_url(f"sqlite:///{db}") == str(db)
    assert parse_sqlite_url("sqlite:///:memory:") == ":memory:"
    assert parse_sqlite_url(db) == str(db)


def test_claims_idempotency_ledger_and_approvals_survive_restart(tmp_path: Path):
    db_path = tmp_path / "daava.db"
    world = load_world(DATA)

    # Boot 1: file Case 1 + Case 5 ledger run
    s1 = DaavaStore(db_path)
    d1 = Daava(world, FakeSIE(), outbox=DryRunOutbox(), store=s1)
    c1 = TestClient(build_app(d1, SECRET, clock=lambda: NOW))

    r1 = _post(c1, fake_kapso_event(CASE1, sender="919800000101"), "k-1").json()["results"][0]
    cid1 = r1["claim_id"]
    run5 = c1.post("/runs/distributor", json={"party_id": "R-05", "sku": "KF-CB-200"}).json()
    cid5 = run5["claim_id"]
    s1.close()

    # Boot 2: fresh Daava + TestClient pointed at the same SQLite DB
    s2 = DaavaStore(db_path)
    d2 = Daava(world, FakeSIE(), outbox=DryRunOutbox(), store=s2)
    c2 = TestClient(build_app(d2, SECRET, clock=lambda: NOW))

    claims = {c["id"]: c for c in c2.get("/claims").json()}
    assert set(claims) == {cid1, cid5}
    assert claims[cid1]["total"] == "1200.00"
    assert claims[cid5]["total"] == "45000.00"

    # Trace + outbox survived restart
    tr1 = c2.get(f"/claims/{cid1}/trace").json()
    assert tr1["sie_calls"] and tr1["credits_debited"] == 0
    assert len(c2.get("/outbox").json()["sent_dry_run"]) == 1

    # Persisted idempotency key deduplicates retry after restart
    dup = _post(c2, fake_kapso_event(CASE1, sender="919800000101"), "k-1").json()
    assert dup["duplicate"] is True

    # Persisted claimed qty & used_lines prevents double-paying Sharma's invoice line after restart
    dup_claim = _post(c2, fake_kapso_event(CASE1, sender="919800000101"), "k-2").json()["results"][0]
    assert dup_claim["status"] == "ON_HOLD"
    assert dup_claim["claim_id"] == "C-0003"
    d_dup = c2.get(f"/claims/{dup_claim['claim_id']}").json()
    assert d_dup["amount"] == "0"
    assert any(r["code"] == "R-105_NOTHING_AVAILABLE" for r in d_dup["rules"])

    # Human approval on Case 5 after restart updates DB and outbox
    apr = c2.post(f"/claims/{cid5}/approve", json={"approver_id": "sr-1", "approval_id": "APR-0002"})
    assert apr.status_code == 200 and apr.json()["status"] == "APPROVED"
    s2.close()

    # Boot 3: approval and audit records survive restart cleanly
    s3 = DaavaStore(db_path)
    d3 = Daava(world, FakeSIE(), outbox=DryRunOutbox(), store=s3)
    c3 = TestClient(build_app(d3, SECRET, clock=lambda: NOW))
    assert c3.get(f"/claims/{cid5}").json()["status"] == "APPROVED"
    audit = c3.get("/audit").json()
    assert audit["persisted"] is True and audit["verified"] is True and audit["count"] == 4
    s3.close()


def test_pending_clarification_survives_restart(tmp_path: Path, monkeypatch):
    db_path = tmp_path / "clarify.db"
    world = load_world(DATA)
    real = matcher.decide

    def force_tie(index, text, policy=None, **kw):
        d = real(index, text, policy or matcher.Policy(), **kw)
        if index is d1.sku_index and "restrict_to" not in kw and "wala claim" in text:
            return matcher.Decision(matcher.Outcome.AMBIGUOUS, None, d.candidates, "forced tie",
                                    options=["KF-CB-200", "KF-CB-075"])
        return d

    monkeypatch.setattr("apps.daava.backend.engine.pipeline.decide", force_tie)

    s1 = DaavaStore(db_path)
    d1 = Daava(world, FakeSIE(), outbox=DryRunOutbox(), store=s1)
    c1 = TestClient(build_app(d1, SECRET, clock=lambda: NOW))
    asked = _post(c1, fake_kapso_event("Verma ji ka crunchy bites wala claim daal do, 40 peti.",
                                       sender="919800000103"), "clar-1").json()["results"][0]
    assert asked["status"] == "NEEDS_CLARIFICATION"
    s1.close()

    # Restart before salesman answers "200 wala"
    s2 = DaavaStore(db_path)
    d2 = Daava(world, FakeSIE(), outbox=DryRunOutbox(), store=s2)
    c2 = TestClient(build_app(d2, SECRET, clock=lambda: NOW))
    answered = _post(c2, fake_kapso_event("200 wala", sender="919800000103"), "clar-2").json()["results"][0]
    assert answered["status"] == "PENDING_APPROVAL" and "₹600.00" in answered["reply"]
    s2.close()
