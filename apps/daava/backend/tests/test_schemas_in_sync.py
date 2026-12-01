"""DAAVA-014: Ensure committed JSON Schemas stay in sync with Pydantic models and validate outputs."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from fastapi.testclient import TestClient

from kit.mocks import fake_kapso_event

from apps.daava.backend.api.app import build_app
from apps.daava.backend.api.demo import LocalFixtureMedia, replay_demo_cases
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.messaging.outbox import DryRunOutbox
from apps.daava.backend.models.claim import Claim
from apps.daava.backend.models.message import OutboundMessage
from apps.daava.backend.models.schemas import ClaimDossier, DEFAULT_SCHEMA_DIR, SCHEMA_MODELS, render_schema_json
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"
SECRET = "schema-test-secret"
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)


def test_committed_json_schemas_match_pydantic_models():
    for name, model in SCHEMA_MODELS.items():
        path = DEFAULT_SCHEMA_DIR / f"{name}.schema.json"
        assert path.is_file(), f"Missing schema file: {path} (run python -m apps.daava.backend.models.schemas)"
        actual = path.read_text(encoding="utf-8")
        expected = render_schema_json(model)
        assert actual == expected, f"Schema drift in {path.name}; regenerate with backend/models/schemas.py"


def test_schemas_endpoint_exposes_all_models():
    daava = Daava(load_world(DATA), FakeSIE(), outbox=DryRunOutbox())
    client = TestClient(build_app(daava, SECRET, clock=lambda: NOW))
    r = client.get("/schemas")
    assert r.status_code == 200
    assert set(r.json()) == set(SCHEMA_MODELS)


def test_live_pipeline_outputs_validate_against_exported_schemas():
    world = load_world(DATA)
    daava = Daava(world, FakeSIE(), outbox=DryRunOutbox(), media=LocalFixtureMedia(DATA))
    replay_demo_cases(daava, clock=lambda: NOW)

    assert daava.claims, "expected replayed demo claims"
    for cid, claim in daava.claims.items():
        Claim.model_validate(claim.model_dump(mode="json"))
        ClaimDossier.model_validate(daava.dossiers[cid])

    # Exercise both APPROVED and REJECTED transitions and validate updated dossiers
    pending_ids = [cid for cid, c in daava.claims.items() if c.status.value == "PENDING_APPROVAL"]
    hold_ids = [cid for cid, c in daava.claims.items() if c.status.value == "ON_HOLD"]
    assert pending_ids and hold_ids

    daava.approve(pending_ids[0], "sr-1", "APR-100", now=NOW)
    ClaimDossier.model_validate(daava.dossiers[pending_ids[0]])

    daava.reject(hold_ids[0], "acc-1", "Expired invoice date", now=NOW)
    ClaimDossier.model_validate(daava.dossiers[hold_ids[0]])

    for out_msg in daava.outbox.sent + daava.outbox.held:
        OutboundMessage.model_validate(json.loads(out_msg.model_dump_json()))
