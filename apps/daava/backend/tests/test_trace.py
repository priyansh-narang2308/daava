"""DAAVA-065: Claim execution trace, audit history, and PII redaction tests."""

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
from apps.daava.backend.messaging.outbox import DryRunOutbox
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"
SECRET = "trace-test-secret"
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)


def _signed_post(client: TestClient, payload: dict, key: str = "tr-1"):
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    sig = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    return client.post(
        "/webhooks/kapso",
        content=raw,
        headers={"X-Webhook-Signature": sig, "X-Idempotency-Key": key},
    )


def test_trace_records_steps_models_latencies_and_zero_credits():
    daava = Daava(load_world(DATA), FakeSIE(), outbox=DryRunOutbox())
    client = TestClient(build_app(daava, SECRET, clock=lambda: NOW))

    msg = "Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha."
    res = _signed_post(client, fake_kapso_event(msg, sender="919800000101")).json()["results"][0]
    claim_id = res["claim_id"]

    tr = client.get(f"/claims/{claim_id}/trace").json()
    assert tr["claim_id"] == claim_id
    assert tr["credits_debited"] == 0
    step_names = [s["step"] for s in tr["steps"]]
    assert "sie_extract" in step_names
    assert "sku_match" in step_names
    assert "rules" in step_names
    assert "sie_calls" in step_names
    assert tr["sie_calls"], "expected at least one recorded SIE call in trace"
    for call in tr["sie_calls"]:
        assert call["credits"] == 0
        assert "model" in call and "ms" in call and "served_by" in call

    dl = client.get(f"/claims/{claim_id}/trace?download=1")
    assert dl.status_code == 200
    assert f"trace-{claim_id}.json" in dl.headers.get("content-disposition", "")


def test_trace_and_activity_redact_pii():
    daava = Daava(load_world(DATA), FakeSIE(), outbox=DryRunOutbox())
    client = TestClient(build_app(daava, SECRET, clock=lambda: NOW))

    text_with_pii = (
        "Namaste bhaiya, Sharma Kirana se GSTIN 23AAAPS1201K1Z7 call 9876543210, "
        "crunchy bites bada pack 60 peti."
    )
    res = _signed_post(client, fake_kapso_event(text_with_pii, sender="919800000101")).json()["results"][0]
    claim_id = res["claim_id"]

    rj = client.post(
        f"/claims/{claim_id}/reject",
        json={"approver_id": "acc-1", "reason": "Wrong phone 9876543210 and GSTIN 23AAAPS1201K1Z7"},
    )
    assert rj.status_code == 200

    trace_json = json.dumps(client.get(f"/claims/{claim_id}/trace").json())
    activity_json = json.dumps(client.get("/activity").json())
    for blob in (trace_json, activity_json):
        assert "9876543210" not in blob
        assert "23AAAPS1201K1Z7" not in blob
        assert "[PHONE]" in blob and "[GSTIN]" in blob
