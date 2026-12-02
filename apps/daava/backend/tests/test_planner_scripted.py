"""Tests for deterministic ScriptedPlanner and POST /agent/plan (DAAVA-054)."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from apps.daava.backend.agent.planner import run_agent_claim
from apps.daava.backend.api.app import build_app
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.money import Money
from apps.daava.backend.models.schemas import ClaimDossier
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"


def test_scripted_planner_runs_demo_case_1_and_passes_all_verifiers():
    daava = Daava(load_world(DATA), FakeSIE())
    res = run_agent_claim(
        daava,
        "Namaste bhaiya, Sharma Kirana se. November mein crunchy bites 200g 60 peti liya tha.",
        sender_phone="919800000101",
        received_on="2026-12-02",
        mode="scripted",
        save_trace=False,
    )
    assert res["status"] == "PENDING_APPROVAL"
    assert res["trace_status"] == "done"
    assert res["spend_usd"] == 0.0
    assert res["verifier_failures"] == []
    assert res["dossier"] is not None
    assert Money(res["dossier"]["amount"]) == Money("1200")
    ClaimDossier.model_validate(res["dossier"])
    assert res["reply"]["language"] == "hi-Latn"
    assert res["reply"]["guard_label"] == "SAFE"


def test_scripted_planner_abstains_cleanly_on_ambiguous_case():
    daava = Daava(load_world(DATA), FakeSIE())
    res = run_agent_claim(
        daava,
        "Verma ji ka crunchy bites wala claim daal do, 40 peti.",
        sender_phone="919800000103",
        received_on="2026-12-02",
        mode="scripted",
        save_trace=False,
    )
    assert res["status"] == "NEEDS_CLARIFICATION"
    assert res["trace_status"] == "done"
    assert res["dossier"] is None
    assert res["reply"]["guard_label"] == "SAFE"
    assert res["verifier_failures"] == []


def test_post_agent_plan_endpoint():
    app = build_app(Daava(load_world(DATA), FakeSIE()), "test-secret", env_name="development")
    client = TestClient(app)
    resp = client.post(
        "/agent/plan",
        json={
            "text": "Sharma Kirana se crunchy bites 200g 60 peti claim",
            "sender_phone": "919800000101",
            "mode": "scripted",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "PENDING_APPROVAL"
    assert Money(body["dossier"]["amount"]) == Money("1200")

    bad = client.post("/agent/plan", json={"text": "test", "mode": "claude"})
    assert bad.status_code == 400


def test_agent_verifier_stays_consistent_after_prior_claim_exists():
    from apps.daava.backend.api.demo import DEMO_NOW, replay_demo_cases

    daava = Daava(load_world(DATA), FakeSIE())
    replay_demo_cases(daava, clock=lambda: DEMO_NOW)
    res = run_agent_claim(
        daava,
        "Sharma Kirana se crunchy bites 200g 60 peti claim",
        sender_phone="919800000101",
        received_on="2026-12-02",
        mode="scripted",
        save_trace=False,
    )
    assert res["status"] == "ON_HOLD"
    assert res["verifier_failures"] == []
    assert Money(res["dossier"]["amount"]) == Money("0")
