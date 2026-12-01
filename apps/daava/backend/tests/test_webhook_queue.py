"""Tests for asynchronous Kapso webhook queue (`backend/api/webhooks.py`)."""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from kit.mocks import fake_kapso_event

from apps.daava.backend.api.app import build_app, create_app
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.messaging.outbox import DryRunOutbox
from apps.daava.backend.sie.client import FakeSIE
from apps.daava.backend.store.db import DaavaStore

DATA = Path(__file__).resolve().parents[2] / "data"
SECRET = "queue-test-secret"
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)
CASE1 = (
    "Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, "
    "winter scheme ka claim bana do."
)


class SlowFakeSIE(FakeSIE):
    def __init__(self, delay_s: float = 0.15) -> None:
        super().__init__()
        self.delay_s = delay_s

    def encode(self, texts, *, is_query=False):
        if is_query:
            time.sleep(self.delay_s)
        return super().encode(texts, is_query=is_query)


def _post(client: TestClient, payload: dict, *, key: str, secret: str = SECRET, path: str = "/webhooks/kapso"):
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    sig = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return client.post(
        path,
        content=raw,
        headers={"X-Webhook-Signature": sig, "X-Idempotency-Key": key},
    )


def test_async_webhook_returns_202_immediately_and_persists_job(tmp_path: Path):
    db_path = tmp_path / "queue.db"
    store = DaavaStore(db_path)
    daava = Daava(load_world(DATA), SlowFakeSIE(delay_s=0.18), outbox=DryRunOutbox(), store=store)
    app = build_app(daava, SECRET, clock=lambda: NOW, async_webhooks=True)

    with TestClient(app) as client:
        t0 = time.perf_counter()
        resp = _post(client, fake_kapso_event(CASE1, sender="919800000101"), key="q-1")
        elapsed = time.perf_counter() - t0
        assert resp.status_code == 202
        body = resp.json()
        assert body["queued"] is True and body["status"] == "QUEUED"
        assert elapsed < 0.15, f"expected immediate 202 acknowledgement, took {elapsed:.3f}s"

        # Duplicate replay while/after enqueueing must not create another job
        dup = _post(client, fake_kapso_event(CASE1, sender="919800000101"), key="q-1")
        assert dup.status_code == 200 and dup.json()["duplicate"] is True

        assert app.state.webhook_queue.wait_idle(timeout=3.0)
        job = client.get(f"/jobs/{body['job_id']}").json()
        assert job["status"] == "COMPLETED"
        assert job["results"][0]["status"] == "PENDING_APPROVAL"
        assert job["results"][0]["claim_id"] == "C-0001"
        assert len(client.get("/jobs").json()) == 1

    # Persisted job survives store reopen
    reopened = DaavaStore(db_path)
    persisted = reopened.get_webhook_job(body["job_id"])
    assert persisted is not None and persisted["status"] == "COMPLETED"
    assert persisted["results"][0]["claim_id"] == "C-0001"
    reopened.close()


def test_batch_webhook_and_worker_error_isolation():
    class FlakySIE(FakeSIE):
        fail_next = True

        def extract(self, text, labels):
            if self.fail_next:
                self.fail_next = False
                raise RuntimeError("transient worker failure")
            return super().extract(text, labels)

    daava = Daava(load_world(DATA), FlakySIE(), outbox=DryRunOutbox())
    app = build_app(daava, SECRET, clock=lambda: NOW, async_webhooks=False)

    with TestClient(app) as client:
        # ?mode=async works even when async_webhooks defaults to False
        r1 = _post(client, fake_kapso_event(CASE1, sender="919800000101"), key="fail-1", path="/webhooks/kapso?mode=async")
        assert r1.status_code == 202
        batch = {
            "batch": True,
            "data": [
                fake_kapso_event(CASE1, sender="919800000101", msg_id="wamid.B1")["data"],
                {"message": {"id": "wamid.BAD", "from": "919800000101", "type": "sticker"}},
            ],
        }
        r2 = _post(client, batch, key="batch-2", path="/webhooks/kapso?mode=async")
        assert r2.status_code == 202
        assert app.state.webhook_queue.wait_idle(timeout=3.0)

        j1 = client.get(f"/jobs/{r1.json()['job_id']}").json()
        j2 = client.get(f"/jobs/{r2.json()['job_id']}").json()
        assert j1["status"] == "FAILED" and "RuntimeError" in j1["error"]
        assert j2["status"] == "COMPLETED"
        assert [row["status"] for row in j2["results"]] == ["PENDING_APPROVAL", "UNSUPPORTED"]


def test_create_app_defaults_to_async_webhooks(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("DAAVA_ENV", "development")
    monkeypatch.setenv("SIE_BASE_URL", "http://127.0.0.1:8090")
    monkeypatch.setenv("DAAVA_SIE_MODE", "fake")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'factory.db'}")
    monkeypatch.setenv("KAPSO_WEBHOOK_SECRET", SECRET)

    from apps.daava.backend.config import get_settings
    get_settings.cache_clear()
    try:
        app = create_app()
        with TestClient(app) as client:
            assert client.get("/meta").json()["async_webhooks"] is True
            r = _post(client, fake_kapso_event(CASE1, sender="919800000101"), key="c-1")
            assert r.status_code == 202 and r.json()["queued"] is True
            assert app.state.webhook_queue.wait_idle(timeout=3.0)
            assert client.get(f"/jobs/{r.json()['job_id']}").json()["status"] == "COMPLETED"
    finally:
        get_settings.cache_clear()
