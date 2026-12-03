"""DAAVA-022…028: rules engine against RULES_SPEC.md examples and the demo fixtures."""
import datetime as dt
from pathlib import Path

import pytest

from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.claim import ClaimStatus
from apps.daava.backend.models.erp import InvoiceLine, Party
from apps.daava.backend.models.money import Money
from apps.daava.backend.models.scheme import Scheme
from apps.daava.backend.rules.engine import (ApprovalLevel, LedgerView, LineDecisionKind, LineInput, approval_level,
                                             claim_status, evaluate_line, gross)

from .conftest import scheme_kwargs

DATA = Path(__file__).resolve().parents[2] / "data"
RECEIVED = dt.date(2026, 12, 2)
MP = Party(id="R-01", name="Sharma Kirana Store", region="Madhya Pradesh", retailer_class="general trade")


def inv(no, qty, day="2026-11-12", sku="KF-CB-200", party="R-01", line=1):
    return InvoiceLine(invoice_no=no, line_no=line, invoice_date=day, party_id=party, sku_code=sku, qty=qty)


def run(scheme, claimed, lines, refs=(), party=MP, sku="KF-CB-200", **ledger):
    return evaluate_line(scheme, LineInput(party, sku, claimed, RECEIVED, tuple(refs)),
                         LedgerView(tuple(lines), **ledger))


# ---------------------------------------------------------------- R-102 slabs (spec 102-a…k)
@pytest.mark.parametrize("q,amount", [(20, "300"), (35, "525"), (49, "735"), (50, "1000"), (60, "1200"),
                                      (99, "1980"), (100, "2500"), (1800, "45000")])
def test_r102_flat_slabs(demo_scheme, q, amount):
    d = run(demo_scheme, q, [inv("A/1", q)])
    assert d.decision is LineDecisionKind.ELIGIBLE and d.amount == Money(amount)


def test_r102_below_first_slab(demo_scheme):
    d = run(demo_scheme, 19, [inv("A/1", 19)])
    assert d.decision is LineDecisionKind.NOT_ELIGIBLE and "R-102_BELOW_MIN_SLAB" in d.reason_codes
    assert next(r for r in d.results if r.rule_id == "R-102").params["short_by"] == 1


def test_r102_true_up(demo_scheme):
    d = run(demo_scheme, 30, [inv("A/1", 60)], already_claimed_qty=30, already_entitled=Money("450"))
    assert d.amount == Money("750")


def test_r102_incremental():
    s = Scheme(**scheme_kwargs(payout_basis="incremental"))
    assert gross(s, 60) == Money("670")


def test_r102_negative_true_up_holds(demo_scheme):
    d = run(demo_scheme, 20, [inv("A/1", 60)], already_claimed_qty=40, already_entitled=Money("2000"))
    assert d.decision is LineDecisionKind.HOLD and "R-102_NEGATIVE_TRUE_UP" in d.reason_codes


# ---------------------------------------------------------------- R-101 window
@pytest.mark.parametrize("day,code", [("2026-11-01", None), ("2026-11-30", None),
                                      ("2026-12-01", "R-101_DATE_EXPIRED"), ("2026-10-31", "R-101_NOT_STARTED")])
def test_r101_explicit_invoice_dates(demo_scheme, day, code):
    d = run(demo_scheme, 50, [inv("A/1", 50, day)], refs=["A/1"])
    assert (code in d.reason_codes) if code else d.decision is LineDecisionKind.ELIGIBLE


def test_r101_no_invoice_in_window(demo_scheme):
    d = run(demo_scheme, 50, [inv("A/1", 50, "2026-12-03")])
    assert "R-101_NO_INVOICE_IN_WINDOW" in d.reason_codes and d.decision is LineDecisionKind.HOLD


def test_r101_claim_late():
    s = Scheme(**scheme_kwargs(claim_deadline="2026-12-01"))
    d = run(s, 50, [inv("A/1", 50)])
    assert "R-101_CLAIM_LATE" in d.reason_codes


# ---------------------------------------------------------------- R-103 duplicates
def test_r103_duplicate_and_credited(demo_scheme):
    line = inv("NTL/26-27/1142", 60)
    d = run(demo_scheme, 60, [line], refs=["NTL/26/27/1142"], live_claims={line.key: "C-0001"})
    assert "R-103_DUPLICATE_CLAIM" in d.reason_codes and d.amount == Money(0)
    d = run(demo_scheme, 60, [line], refs=["NTL/26/27/1142"], credited=frozenset({line.key}))
    assert "R-103_ALREADY_CREDITED" in d.reason_codes


# ---------------------------------------------------------------- R-104 eligibility
def test_r104_sku_region_class(demo_scheme):
    assert "R-104_SKU_NOT_ELIGIBLE" in run(demo_scheme, 30, [inv("A/1", 30, sku="KF-MM-150")], sku="KF-MM-150").reason_codes
    guj = MP.model_copy(update={"region": "gujarat"})
    assert run(demo_scheme, 30, [inv("A/1", 30)], party=guj).decision is LineDecisionKind.NOT_ELIGIBLE
    mt = MP.model_copy(update={"retailer_class": "modern trade"})
    assert "R-104_CLASS_NOT_ELIGIBLE" in run(demo_scheme, 30, [inv("A/1", 30)], party=mt).reason_codes


# ---------------------------------------------------------------- R-105 reconciliation (spec 105-a…e)
@pytest.mark.parametrize("invoiced,credited_qty,already,claimed,elig,excess,amount,decision", [
    (60, 0, 0, 60, 60, 0, "1200", LineDecisionKind.ELIGIBLE),
    (60, 0, 0, 70, 60, 10, "1200", LineDecisionKind.ELIGIBLE),
    (60, 20, 0, 60, 40, 20, "600", LineDecisionKind.ELIGIBLE),
    (60, 0, 60, 10, 0, 10, "0", LineDecisionKind.HOLD),
])
def test_r105(demo_scheme, invoiced, credited_qty, already, claimed, elig, excess, amount, decision):
    lines = [inv("A/1", invoiced - credited_qty)] + ([inv("A/2", credited_qty)] if credited_qty else [])
    credited = frozenset({lines[1].key}) if credited_qty else frozenset()
    entitled = gross(demo_scheme, already) if already else Money(0)
    d = run(demo_scheme, claimed, lines, credited=credited, already_claimed_qty=already, already_entitled=entitled)
    assert (d.eligible_qty, d.excess_qty, d.decision) == (elig, excess, decision)
    if already == 0:
        assert d.amount == Money(amount)


def test_unknown_invoice_reference_holds(demo_scheme):
    d = run(demo_scheme, 60, [inv("A/1", 60)], refs=["ZZ/99"])
    assert d.reason_codes == ["R-105_INVOICE_NOT_IN_LEDGER"]


# ---------------------------------------------------------------- R-106 and claim status
@pytest.mark.parametrize("total,level", [("0", ApprovalLevel.NONE), ("1200", ApprovalLevel.STANDARD),
                                         ("24999.99", ApprovalLevel.STANDARD), ("25000", ApprovalLevel.SENIOR),
                                         ("45000", ApprovalLevel.SENIOR)])
def test_r106_levels(total, level):
    assert approval_level(Money(total)) is level


# ---------------------------------------------------------------- demo cases from the fixtures
@pytest.fixture(scope="module")
def world():
    return load_world(DATA)


def view(world, party, sku):
    return LedgerView(tuple(world.lines_for(party, sku)), credited=frozenset(world.credited_keys()),
                      line_evidence=world.line_evidence)


@pytest.mark.parametrize("case,party,sku,claimed,refs,status,amount,held", [
    (1, "R-01", "KF-CB-200", 60, (), ClaimStatus.PENDING_APPROVAL, "1200", "0"),
    (2, "R-02", "KF-CB-200", 35, (), ClaimStatus.PENDING_APPROVAL, "525", "0"),
    ("3b", "R-03", "KF-CB-200", 40, (), ClaimStatus.PENDING_APPROVAL, "600", "0"),
    (4, "R-04", "KF-CB-075", 50, ("NTL/26/27/1290",), ClaimStatus.ON_HOLD, "0", "1000"),
    (5, "R-05", "KF-CB-200", None, (), ClaimStatus.PENDING_APPROVAL, "45000", "0"),
])
def test_demo_cases(world, case, party, sku, claimed, refs, status, amount, held):
    scheme = world.schemes["SCH-KF-2026-11"]
    d = evaluate_line(scheme, LineInput(world.parties[party], sku, claimed, RECEIVED, refs), view(world, party, sku))
    assert claim_status([d]) is status
    assert (d.amount, d.held_amount) == (Money(amount), Money(held))
    if case == 4:
        assert d.reason_codes == ["R-101_DATE_EXPIRED"]
        assert all(len(r.evidence) > 0 for r in d.results)  # every rule cites the circular or the ledger
    if case == 5:
        assert len(d.used_lines) == 12 and approval_level(d.amount) is ApprovalLevel.SENIOR


def test_credited_trap_holds(world):
    scheme = world.schemes["SCH-KF-2026-11"]
    d = evaluate_line(scheme, LineInput(world.parties["R-04"], "KF-CB-200", 30, RECEIVED, ("NTL/26/27/1185",)),
                      view(world, "R-04", "KF-CB-200"))
    assert "R-103_ALREADY_CREDITED" in d.reason_codes and claim_status([d]) is ClaimStatus.ON_HOLD


def test_all_not_eligible_is_no_entitlement(world):
    scheme = world.schemes["SCH-KF-2026-11"]
    d = evaluate_line(scheme, LineInput(world.parties["R-01"], "KF-MM-150", 30, RECEIVED),
                      view(world, "R-01", "KF-MM-150"))
    assert claim_status([d]) is ClaimStatus.NO_ENTITLEMENT


def test_not_eligible_sku_never_bought_is_no_entitlement_not_hold(world):
    """Found by the DAAVA-019 labels: ineligible SKU with no invoices must not become ON_HOLD (RULES_SPEC §1)."""
    scheme = world.schemes["SCH-KF-2026-11"]
    d = evaluate_line(scheme, LineInput(world.parties["R-05"], "KF-MM-400", 50, RECEIVED),
                      view(world, "R-05", "KF-MM-400"))
    assert d.excess_qty == 50 and "R-104_SKU_NOT_ELIGIBLE" in d.reason_codes
    assert claim_status([d]) is ClaimStatus.NO_ENTITLEMENT


@pytest.mark.parametrize("party,sku,claimed,line", [
    ("R-01", "KF-CB-200", 60, "50-99 cases"),
    ("R-02", "KF-CB-200", 35, "20-49 cases"),
    ("R-05", "KF-CB-200", None, "100"),
])
def test_r102_cites_applied_slab_line(world, party, sku, claimed, line):
    scheme = world.schemes["SCH-KF-2026-11"]
    d = evaluate_line(scheme, LineInput(world.parties[party], sku, claimed, RECEIVED), view(world, party, sku))
    r102 = next(r for r in d.results if r.rule_id == "R-102")
    slab_quotes = [e.quote for e in r102.evidence if e.quote in {q.quote for q in scheme.field_evidence["slabs"]}]
    assert len(slab_quotes) == 1 and slab_quotes[0].strip().startswith(line)


def test_test_phone_alias_maps_to_fictional_party(world, monkeypatch):
    monkeypatch.setenv("DAAVA_TEST_PHONE_ALIASES", "+919999900001=R-01")
    assert world.party_by_phone("919999900001").id == "R-01"
    monkeypatch.delenv("DAAVA_TEST_PHONE_ALIASES")
    assert world.party_by_phone("919999900001") is None
