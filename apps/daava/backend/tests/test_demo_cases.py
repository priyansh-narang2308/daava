"""End-to-end tests for the 5 canonical synthetic demo cases (DAAVA-075, DEMO_CASES_SPEC)."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
from pathlib import Path

from fastapi.testclient import TestClient

from apps.daava.backend.api.app import build_app
from apps.daava.backend.api.demo import LocalFixtureMedia
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.image import ocr_result
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.message import GuardLabel, OutboundStatus
from apps.daava.backend.models.schemas import ClaimDossier
from apps.daava.backend.rules.engine import LedgerView, LineInput, evaluate_line
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"
DEMO_SPEC = json.loads((DATA / "demo" / "cases.json").read_text(encoding="utf-8"))
SECRET = "demo-cases-test-secret"
# Text LightOnOCR-3-4B returned for data/images/chit_verma_crunchy.jpg on SIE Serverless
# (evals/results/ocr_probe_20261204_105552.json); replayed offline so the test needs no network.
RECORDED_CHIT_OCR = ("Verma Provision Store\n\nIndore\n\nKurkuri winter scheme claim\n\n"
                     "Crunchy Bites chhota pack\n\n40 peti\n\nNov 17 wala maal")


def _recorded_ocr(data: bytes):
    return ocr_result(RECORDED_CHIT_OCR, data, engine="sie-serverless:recorded")


def _signed_headers(raw: bytes, key: str) -> dict[str, str]:
    sig = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    return {
        "X-Webhook-Signature": sig,
        "X-Idempotency-Key": key,
        "Content-Type": "application/json",
    }


def test_five_demo_cases_end_to_end_match_rule_engine_and_contracts():
    world = load_world(DATA)
    scheme = world.schemes[DEMO_SPEC["scheme_id"]]
    as_of = dt.datetime.fromisoformat(DEMO_SPEC["as_of"])

    daava = Daava(world, FakeSIE(), media=LocalFixtureMedia(DATA), ocr=_recorded_ocr)
    app = build_app(daava, SECRET, clock=lambda: as_of, env_name="development", async_webhooks=False)
    client = TestClient(app)

    claim_by_spec: dict[str, str] = {}
    formats_seen: set[str] = set()
    languages_seen: set[str] = set()

    for idx, case in enumerate(DEMO_SPEC["webhook_events"], 1):
        msg_type = case["payload"]["data"]["message"]["type"]
        formats_seen.add(msg_type)
        raw = json.dumps(case["payload"], ensure_ascii=False).encode("utf-8")
        resp = client.post("/webhooks/kapso", content=raw, headers=_signed_headers(raw, f"e2e-{idx}"))
        assert resp.status_code == 200
        body = resp.json()
        assert body["duplicate"] is False
        res = body["results"][0]
        assert res["status"] == case["expected_status"], case["id"]
        languages_seen.add(case["expected_language"])

        cid = res.get("claim_id")
        if cid:
            claim_by_spec[case["id"]] = cid
            dossier = client.get(f"/claims/{cid}").json()
            # Recompute expected decision independently from raw ledger + scheme rules (no hardcoded answers)
            party = world.parties[case["party_id"]]
            dec = evaluate_line(
                scheme,
                LineInput(party, case["sku_code"], case["claimed_qty"], as_of.date(), case.get("invoice_refs", [])),
                LedgerView(tuple(world.lines_for(party.id, case["sku_code"])),
                           credited=frozenset(world.credited_keys()),
                           line_evidence=world.line_evidence),
            )
            assert dossier["amount"] == str(dec.amount.amount)
            assert dossier["held_amount"] == str(dec.held_amount.amount)
            assert dossier["quantity"]["eligible"] == dec.eligible_qty
            assert dossier["explanations"]["language"] == case["expected_language"]
            for code in case.get("expected_reason_codes", []):
                assert any(r["code"] == code for r in dossier["rules"])

    # Format & language coverage (D1: >=3 input formats + ERP CSV + >=2 languages)
    assert {"text", "audio", "document", "image"}.issubset(formats_seen)
    assert {"en", "hi-Latn", "hi-Deva"}.issubset(languages_seen)

    # Case 5: distributor ERP ledger run -> SENIOR approval gate
    run_spec = DEMO_SPEC["distributor_run"]
    run_resp = client.post(
        "/runs/distributor",
        json={"party_id": run_spec["party_id"], "sku": run_spec["sku_code"]},
    )
    assert run_resp.status_code == 200
    d5 = run_resp.json()
    expected_dec5 = evaluate_line(
        scheme,
        LineInput(world.parties[run_spec["party_id"]], run_spec["sku_code"], None, as_of.date()),
        LedgerView(tuple(world.lines_for(run_spec["party_id"], run_spec["sku_code"])),
                   credited=frozenset(world.credited_keys()),
                   line_evidence=world.line_evidence),
    )
    assert d5["status"] == run_spec["expected_status"]
    assert d5["approval_level"] == run_spec["expected_approval_level"]
    assert d5["amount"] == str(expected_dec5.amount.amount)

    # Approve Case 5 cleanly as senior approver
    apr = client.post(
        f"/claims/{d5['claim_id']}/approve",
        json={"approver_id": "senior-approver-1", "approval_id": "APR-CASE5"},
    )
    assert apr.status_code == 200 and apr.json()["status"] == "APPROVED"

    # Every dossier validates cleanly against ClaimDossier JSON Schema & every outbox notice passed the guard
    for cid in daava.dossiers:
        ClaimDossier.model_validate(daava.dossiers[cid])
    outbox = client.get("/outbox").json()
    assert outbox["sent_dry_run"]
    assert outbox["held"] == []
    for msg in outbox["sent_dry_run"]:
        assert msg["status"] == OutboundStatus.SENT.value
        assert msg["guard"]["label"] == GuardLabel.SAFE.value
