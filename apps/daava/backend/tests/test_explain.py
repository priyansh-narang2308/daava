"""Tests for deterministic multilingual explanation builder (DAAVA-029)."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from apps.daava.backend.api.demo import DEMO_NOW, replay_demo_cases
from apps.daava.backend.engine.explain import build_explanations
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.claim import Claim, ClaimLine
from apps.daava.backend.models.erp import normalise_invoice_no
from apps.daava.backend.models.evidence import EvidenceRef, sha256_hex
from apps.daava.backend.models.message import Language
from apps.daava.backend.models.money import Money, fmt_inr
from apps.daava.backend.models.schemas import ClaimDossier
from apps.daava.backend.rules.engine import LedgerView, LineInput, evaluate_line
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"


def _run_world_case(party_id: str, sku: str, qty: int | None, received_on: dt.date, refs=(), *, live_claims=None):
    world = load_world(DATA)
    scheme = world.schemes["SCH-KF-2026-11"]
    party = world.parties[party_id]
    ledger = LedgerView(
        tuple(world.lines_for(party_id, sku)),
        credited=frozenset(world.credited_keys()),
        live_claims=live_claims or {},
        line_evidence=world.line_evidence,
    )
    norm_refs = [normalise_invoice_no(r) for r in refs]
    dec = evaluate_line(scheme, LineInput(party, sku, qty, received_on, norm_refs), ledger)
    ev = [world.line_evidence[ln.key] for ln in dec.used_lines if ln.key in world.line_evidence]
    if not ev:
        ev = [EvidenceRef(doc_id="test", sha256=sha256_hex("test"), quote="test")]
    line = ClaimLine(
        line_id="L1",
        sku_code=sku,
        claimed_qty=qty,
        invoice_refs=norm_refs,
        evidence=ev,
        eligible_qty=dec.eligible_qty,
        amount=dec.amount,
        held_amount=dec.held_amount,
        reason_codes=dec.reason_codes,
    )
    claim = Claim(id="C-9999", scheme_id=scheme.id, party_id=party_id, received_on=received_on, lines=[line])
    return world, scheme, claim, dec


def test_explanations_across_languages_cite_exact_money_quantities_and_quotes():
    world, scheme, claim, dec = _run_world_case("R-01", "KF-CB-200", 60, dt.date(2026, 11, 15))
    sku_name = world.skus["KF-CB-200"].name
    expected_amt = fmt_inr(dec.amount)

    for lang in (Language.EN, Language.HI_LATN, Language.HI_DEVA):
        exp = build_explanations(dec, scheme, claim, lang=lang, sku_name=sku_name)
        assert exp["language"] == lang.value
        assert expected_amt in exp["summary_en"]
        assert expected_amt in exp["summary_localized"]
        assert str(dec.eligible_qty) in exp["summary_en"]
        assert str(dec.eligible_qty) in exp["summary_localized"]
        assert exp["by_rule"]
        r102 = next(r for r in exp["by_rule"] if r["rule"] == "R-102")
        assert expected_amt in r102["en"]
        assert expected_amt in r102["localized"]
        assert r102["quotes"]


def test_explanations_cover_hold_below_slab_and_duplicate_deterministically():
    # Below minimum slab (R-102_BELOW_MIN_SLAB)
    world, scheme, claim, dec = _run_world_case("R-01", "KF-CB-200", 10, dt.date(2026, 11, 15))
    exp = build_explanations(dec, scheme, claim, lang=Language.HI_LATN)
    r102 = next(r for r in exp["by_rule"] if r["rule"] == "R-102")
    assert r102["code"] == "R-102_BELOW_MIN_SLAB"
    assert fmt_inr(Money(0)) in r102["en"]
    assert fmt_inr(Money(0)) in r102["localized"]

    # Expired invoice date (R-101_DATE_EXPIRED)
    world, scheme, claim, dec = _run_world_case("R-04", "KF-CB-075", 50, dt.date(2026, 12, 2), refs=["NTL/26-27/1290"])
    exp_date = build_explanations(dec, scheme, claim, lang=Language.HI_DEVA)
    r101 = next(r for r in exp_date["by_rule"] if r["rule"] == "R-101")
    assert r101["code"] == "R-101_DATE_EXPIRED"
    assert normalise_invoice_no("NTL/26-27/1290") in r101["en"]
    assert r101["quotes"]

    # Duplicate claim (R-103_DUPLICATE_CLAIM)
    lines = world.lines_for("R-01", "KF-CB-200")
    dup_key = next(ln.key for ln in lines if ln.invoice_no == normalise_invoice_no("NTL/26-27/1142"))
    world, scheme, claim, dec = _run_world_case(
        "R-01", "KF-CB-200", 60, dt.date(2026, 11, 15), refs=["NTL/26-27/1142"], live_claims={dup_key: "C-0001"}
    )
    exp_dup = build_explanations(dec, scheme, claim, lang=Language.EN)
    r103 = next(r for r in exp_dup["by_rule"] if r["rule"] == "R-103")
    assert r103["code"] == "R-103_DUPLICATE_CLAIM"
    assert "C-0001" in r103["en"]


def test_replay_demo_cases_dossiers_include_valid_schema_explanations():
    daava = Daava(load_world(DATA), FakeSIE())
    replay_demo_cases(daava, clock=lambda: DEMO_NOW)
    assert daava.dossiers
    for cid, dossier in daava.dossiers.items():
        validated = ClaimDossier.model_validate(dossier)
        assert validated.explanations is not None, f"missing explanations for {cid}"
        assert len(validated.explanations.by_rule) == len(validated.rules)
        for line_key in validated.invoice_lines:
            assert line_key in validated.explanations.summary_en
