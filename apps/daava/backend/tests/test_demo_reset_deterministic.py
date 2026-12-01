"""DAAVA-070: Deterministic demo reset and replay tests."""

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
SECRET = "demo-reset-secret"
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)


def _build(env_name: str = "development") -> TestClient:
    daava = Daava(load_world(DATA), FakeSIE(), outbox=DryRunOutbox(), media=LocalFixtureMedia(DATA))
    return TestClient(build_app(daava, SECRET, clock=lambda: NOW, env_name=env_name))


def _strip_timings(dossiers: list[dict]) -> list[dict]:
    cleaned = []
    for d in dossiers:
        copy = {**d}
        if "trace" in copy:
            tr = {**copy["trace"], "total_sie_ms": 0}
            tr["sie_calls"] = [{**c, "ms": 0} for c in tr.get("sie_calls", [])]
            tr["steps"] = [
                {**s, "calls": [{**c, "ms": 0} for c in s.get("calls", [])]}
                if s.get("step") == "sie_calls"
                else s
                for s in tr.get("steps", [])
            ]
            copy["trace"] = tr
        cleaned.append(copy)
    return cleaned


def test_demo_reset_and_replay_yields_identical_dossiers_twice():
    client = _build("development")

    r1 = client.post("/demo/replay")
    assert r1.status_code == 200 and r1.json()["ok"] is True
    claims1 = client.get("/claims").json()
    dossiers1 = _strip_timings([client.get(f"/claims/{c['id']}").json() for c in claims1])
    outbox1 = client.get("/outbox").json()

    # Mutate state manually (approve a pending claim), then replay and confirm clean identical snapshot
    pending = [c for c in claims1 if c["status"] == "PENDING_APPROVAL"]
    assert pending
    client.post(
        f"/claims/{pending[0]['id']}/approve",
        json={"approver_id": "acc-1", "approval_id": "APR-TMP"},
    )

    r2 = client.post("/demo/replay")
    assert r2.status_code == 200 and r2.json()["ok"] is True
    claims2 = client.get("/claims").json()
    dossiers2 = _strip_timings([client.get(f"/claims/{c['id']}").json() for c in claims2])
    outbox2 = client.get("/outbox").json()

    assert claims1 == claims2
    assert dossiers1 == dossiers2
    assert outbox1 == outbox2

    rst = client.post("/demo/reset")
    assert rst.status_code == 200 and rst.json()["claims"] == 0
    assert client.get("/claims").json() == []
    assert client.get("/outbox").json() == {"sent_dry_run": [], "held": []}


def test_demo_controls_disabled_when_not_development():
    client = _build("production")
    assert client.post("/demo/reset").status_code == 403
    assert client.post("/demo/replay").status_code == 403
    assert client.post(
        "/demo/message",
        json={"sender_phone": "919800000101", "text": "test message", "format": "text"},
    ).status_code == 403
