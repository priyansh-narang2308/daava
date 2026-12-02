"""Tests for typed Daava agent tool registry (DAAVA-053)."""
from __future__ import annotations

from pathlib import Path

from apps.daava.backend.agent.tools import build_daava_tools
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.money import Money
from apps.daava.backend.models.schemas import ClaimDossier
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"


def test_agent_tool_registry_validates_inputs_and_executes_typed_workflow():
    daava = Daava(load_world(DATA), FakeSIE())
    reg = build_daava_tools(daava)

    expected_tools = {
        "inspect_circular",
        "extract_message_fields",
        "match_party",
        "match_sku",
        "resolve_claim_scheme",
        "compute_entitlement",
        "build_claim_dossier",
        "draft_reply",
        "request_approval",
    }
    assert expected_tools.issubset({d["name"] for d in reg.definitions()})

    circ = reg.run("inspect_circular", {})
    assert circ["id"] == "SCH-KF-2026-11"

    ext = reg.run("extract_message_fields", {"text": "Sharma Kirana 60 peti Crunchy Bites 200g"})
    assert ext["quantities"][0]["cases"] == 60

    party = reg.run("match_party", {"sender_phone": "919800000101", "text": "Sharma Kirana"})
    assert party["party_id"] == "R-01"

    sku = reg.run("match_sku", {"text": "Crunchy Bites 200g"})
    assert sku["sku_code"] == "KF-CB-200"

    sch = reg.run("resolve_claim_scheme", {"sku_code": "KF-CB-200", "party_id": "R-01", "claim_date": "2026-12-02"})
    assert sch["scheme_id"] == "SCH-KF-2026-11"

    ent = reg.run(
        "compute_entitlement",
        {"party_id": "R-01", "sku_code": "KF-CB-200", "scheme_id": "SCH-KF-2026-11", "claimed_qty": 60},
    )
    assert Money(ent["amount"]) == Money("1200")
    assert ent["eligible_qty"] == 60

    dossier = reg.run(
        "build_claim_dossier",
        {"party_id": "R-01", "sku_code": "KF-CB-200", "scheme_id": "SCH-KF-2026-11", "claimed_qty": 60},
    )
    ClaimDossier.model_validate(dossier)

    reply = reg.run(
        "draft_reply",
        {
            "kind": "pending",
            "lang": "hi-Latn",
            "party_id": "R-01",
            "sku_code": "KF-CB-200",
            "scheme_id": "SCH-KF-2026-11",
            "qty": 60,
            "amount": "1200",
        },
    )
    assert reply["guard_label"] == "SAFE"
    assert reply["language"] == "hi-Latn"


def test_agent_tool_schema_validation_rejects_bad_args():
    daava = Daava(load_world(DATA), FakeSIE())
    reg = build_daava_tools(daava)

    try:
        reg.run("match_sku", {"unknown_arg": 123})
    except ValueError as exc:
        assert "missing=" in str(exc)
    else:
        raise AssertionError("expected ValueError for invalid tool args")
