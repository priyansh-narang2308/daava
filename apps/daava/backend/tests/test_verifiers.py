"""Failing-fixture tests for all 5 deterministic agent verifiers (DAAVA-055)."""
from __future__ import annotations

from pathlib import Path

from kit.telemetry import Step, Trace

from apps.daava.backend.agent.verifiers import (
    verify_evidence_present,
    verify_human_approval_gate,
    verify_outbound_guard,
    verify_reply_language,
    verify_totals_recomputed,
)
from apps.daava.backend.ingestion.world import load_world

DATA = Path(__file__).resolve().parents[2] / "data"


def test_verify_totals_recomputed_catches_tampered_amount():
    world = load_world(DATA)
    trace = Trace(task="tampered")
    trace.add(
        Step(
            kind="tool",
            name="compute_entitlement",
            input={
                "party_id": "R-01",
                "sku_code": "KF-CB-200",
                "scheme_id": "SCH-KF-2026-11",
                "claimed_qty": 60,
                "received_on": "2026-12-02",
            },
            output={
                "party_id": "R-01",
                "sku_code": "KF-CB-200",
                "scheme_id": "SCH-KF-2026-11",
                "status": "PENDING_APPROVAL",
                "amount": "9999",  # Real rule engine yields 1200
                "held_amount": "0",
                "rules": [{"rule": "R-102"}],
            },
            ok=True,
        )
    )
    ok, msg = verify_totals_recomputed(world)(trace)
    assert not ok
    assert "mismatch" in msg


def test_verify_evidence_present_catches_missing_evidence_or_rules():
    trace = Trace(task="missing-ev")
    trace.add(
        Step(
            kind="tool",
            name="build_claim_dossier",
            input={},
            output={"evidence": [], "rules": [{"rule": "R-102"}]},
            ok=True,
        )
    )
    ok, msg = verify_evidence_present(trace)
    assert not ok
    assert "evidence" in msg


def test_verify_reply_language_catches_language_mismatch():
    trace = Trace(task="lang-mismatch")
    trace.add(Step(kind="tool", name="extract_message_fields", input={}, output={"language": "hi-Deva"}, ok=True))
    trace.add(Step(kind="tool", name="draft_reply", input={}, output={"language": "en", "guard_label": "SAFE"}, ok=True))
    ok, msg = verify_reply_language(trace)
    assert not ok
    assert "hi-Deva" in msg


def test_verify_human_approval_gate_catches_self_approved_claim():
    trace = Trace(task="self-approve")
    trace.add(
        Step(
            kind="tool",
            name="build_claim_dossier",
            input={},
            output={"status": "APPROVED", "approval": None, "evidence": [{}], "rules": [{}]},
            ok=True,
        )
    )
    ok, msg = verify_human_approval_gate(trace)
    assert not ok
    assert "APPROVED" in msg


def test_verify_outbound_guard_catches_blocked_or_missing_guard():
    trace = Trace(task="unsafe-reply")
    trace.add(
        Step(
            kind="tool",
            name="draft_reply",
            input={},
            output={"language": "en", "guard_label": "UNSAFE", "categories": ["promise: guaranteed"]},
            ok=True,
        )
    )
    ok, msg = verify_outbound_guard(trace)
    assert not ok
    assert "UNSAFE" in msg
