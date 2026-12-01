"""PII & secret leakage checks across traces, activity, audit, outbox, and meta (DAAVA-079)."""
from __future__ import annotations

import json
from pathlib import Path
import re

from fastapi.testclient import TestClient

from apps.daava.backend.api.app import build_app
from apps.daava.backend.api.demo import DEMO_NOW, LocalFixtureMedia, replay_demo_cases
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.sie.client import FakeSIE
from apps.daava.backend.store.db import DaavaStore

DATA = Path(__file__).resolve().parents[2] / "data"
_SECRET_RE = re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_\-]{20,})\b")
_RAW_PHONE_RE = re.compile(r"\b9198\d{8}\b")
_AADHAAR_RE = re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b")


def test_non_demo_meta_and_outbox_mask_phones_and_disable_demo_controls(tmp_path):
    store = DaavaStore(tmp_path / "daava.db")
    daava = Daava(load_world(DATA), FakeSIE(), media=LocalFixtureMedia(DATA), store=store)
    replay_demo_cases(daava, clock=lambda: DEMO_NOW)
    daava.run_distributor("R-05", "KF-CB-200", as_of=DEMO_NOW)

    client = TestClient(build_app(daava, "prod-secret", env_name="production", demo_enabled=False))

    meta = client.get("/meta").json()
    assert meta["demo_controls_enabled"] is False
    assert all(p["phone"] is None and p["masked_phone"].startswith("…") for p in meta["parties"])

    outbox = client.get("/outbox").json()
    assert outbox["sent_dry_run"]
    for msg in outbox["sent_dry_run"] + outbox["held"]:
        assert not _RAW_PHONE_RE.search(msg["to"]["phone"] or "")
        assert msg["to"]["phone"].startswith("…")

    assert client.post("/demo/reset").status_code == 403
    assert client.post("/demo/replay").status_code == 403


def test_trace_activity_and_audit_logs_contain_no_pii_or_secrets(tmp_path):
    store = DaavaStore(tmp_path / "daava.db")
    daava = Daava(load_world(DATA), FakeSIE(), media=LocalFixtureMedia(DATA), store=store)
    replay_demo_cases(daava, clock=lambda: DEMO_NOW)
    client = TestClient(build_app(daava, "test-secret", env_name="development"))

    cid = next(c.id for c in daava.claims.values() if c.status.value == "PENDING_APPROVAL")
    fake_tok = "sk-" + "abc12345678901234567"
    assert client.post(
        f"/claims/{cid}/reject",
        json={"approver_id": "acc-1", "reason": f"Suspicious Aadhaar 2345 6789 0123 and token {fake_tok}"},
    ).status_code == 200

    payloads = [client.get(f"/claims/{c}/trace").json() for c in daava.claims]
    payloads.append(client.get("/activity").json())
    payloads.append(client.get("/audit").json())

    blob = json.dumps(payloads, ensure_ascii=False)
    assert not _RAW_PHONE_RE.search(blob), "raw Indian phone number leaked into traces/activity/audit"
    assert not _AADHAAR_RE.search(blob), "raw Aadhaar pattern leaked into traces/activity/audit"
    assert not _SECRET_RE.search(blob), "API key prefix leaked into traces/activity/audit"
