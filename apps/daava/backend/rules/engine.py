"""Deterministic scheme rules R-101…R-106 (DAAVA-022…028), as frozen in RULES_SPEC.md.

Pure functions: no model, no network, no clock. Every result carries the
numbers its explanation needs (`params`) and the evidence it rests on.
Money is Decimal (models.money); rounding happens once per line via round_paise.
"""
from __future__ import annotations

import re

import datetime as dt
from dataclasses import dataclass, field
from enum import Enum

from ..models.claim import ClaimStatus
from ..models.erp import InvoiceLine, Party
from ..models.evidence import EvidenceRef
from ..models.money import Money, round_paise
from ..models.scheme import PayoutBasis, Scheme

SENIOR_APPROVAL_INR = Money("25000")   # [ours] RULES_SPEC §7; DAAVA_SENIOR_APPROVAL_INR overrides


class Outcome(str, Enum):
    PASS = "PASS"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    HOLD = "HOLD"


class LineDecisionKind(str, Enum):
    ELIGIBLE = "ELIGIBLE"
    HOLD = "HOLD"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"


class ApprovalLevel(str, Enum):
    NONE = "NONE"
    STANDARD = "STANDARD"
    SENIOR = "SENIOR"


@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    outcome: Outcome
    code: str
    params: dict = field(default_factory=dict)
    evidence: tuple[EvidenceRef, ...] = ()


@dataclass(frozen=True)
class LineInput:
    party: Party
    sku_code: str
    claimed_qty: int | None              # None = distributor-initiated run (claim what is available)
    received_on: dt.date
    invoice_refs: tuple[str, ...] = ()   # normalised invoice numbers named by the claimant


@dataclass(frozen=True)
class LedgerView:
    """What the books say for this (party, SKU)."""

    lines: tuple[InvoiceLine, ...]
    credited: frozenset[str] = frozenset()               # InvoiceLine.key settled by credit notes
    live_claims: dict[str, str] = field(default_factory=dict)   # InvoiceLine.key -> claim id holding it
    already_claimed_qty: int = 0
    already_entitled: Money = Money(0)
    line_evidence: dict[str, EvidenceRef] = field(default_factory=dict)


@dataclass
class LineDecision:
    decision: LineDecisionKind
    results: list[RuleResult]
    eligible_qty: int = 0
    excess_qty: int = 0
    amount: Money = Money(0)
    held_amount: Money = Money(0)
    used_lines: tuple[InvoiceLine, ...] = ()

    @property
    def reason_codes(self) -> list[str]:
        return [r.code for r in self.results if r.outcome is not Outcome.PASS]


# ------------------------------------------------------------------ R-102 helpers
def rate(scheme: Scheme, q: int) -> Money:
    slab = scheme.slab_for(q)
    return slab.payout_per_unit if slab else Money(0)


def gross(scheme: Scheme, q: int) -> Money:
    if scheme.payout_basis is PayoutBasis.FLAT:
        return rate(scheme, q) * q
    total = Money(0)
    for s in scheme.slabs:
        top = q if s.max_qty is None else min(q, s.max_qty)
        if top >= s.min_qty:
            total = total + s.payout_per_unit * (top - s.min_qty + 1)
    return total


# ------------------------------------------------------------------ rules
def r104_eligibility(scheme: Scheme, party: Party, sku: str) -> RuleResult:
    ev = scheme.field_evidence
    if sku not in scheme.eligible_skus:
        return RuleResult("R-104", Outcome.NOT_ELIGIBLE, "R-104_SKU_NOT_ELIGIBLE",
                          {"sku": sku, "eligible": sorted(scheme.eligible_skus)}, ev["eligible_skus"])
    if party.region not in scheme.regions:
        return RuleResult("R-104", Outcome.NOT_ELIGIBLE, "R-104_REGION_NOT_ELIGIBLE",
                          {"region": party.region, "regions": sorted(scheme.regions)}, ev["regions"])
    if party.retailer_class not in scheme.retailer_classes:
        return RuleResult("R-104", Outcome.NOT_ELIGIBLE, "R-104_CLASS_NOT_ELIGIBLE",
                          {"class": party.retailer_class, "classes": sorted(scheme.retailer_classes)},
                          ev["retailer_classes"])
    return RuleResult("R-104", Outcome.PASS, "R-104_PASS", {"sku": sku}, ev["eligible_skus"])


def r101_window(scheme: Scheme, inp: LineInput, referenced: list[InvoiceLine],
                all_lines: tuple[InvoiceLine, ...]) -> RuleResult:
    ev = scheme.field_evidence["valid_from"] + scheme.field_evidence["valid_to"]
    window = {"valid_from": scheme.valid_from, "valid_to": scheme.valid_to}
    if scheme.claim_deadline and inp.received_on > scheme.claim_deadline:
        return RuleResult("R-101", Outcome.HOLD, "R-101_CLAIM_LATE",
                          {"received_on": inp.received_on, "claim_deadline": scheme.claim_deadline}, ev)
    for ln in referenced:
        if ln.invoice_date > scheme.valid_to:
            return RuleResult("R-101", Outcome.HOLD, "R-101_DATE_EXPIRED",
                              {"invoice": ln.invoice_no, "invoice_date": ln.invoice_date, **window}, ev)
        if ln.invoice_date < scheme.valid_from:
            return RuleResult("R-101", Outcome.HOLD, "R-101_NOT_STARTED",
                              {"invoice": ln.invoice_no, "invoice_date": ln.invoice_date, **window}, ev)
    if not referenced and not any(scheme.in_window(ln.invoice_date) for ln in all_lines):
        return RuleResult("R-101", Outcome.HOLD, "R-101_NO_INVOICE_IN_WINDOW", window, ev)
    return RuleResult("R-101", Outcome.PASS, "R-101_PASS", window, ev)


def r103_duplicates(referenced: list[InvoiceLine], ledger: LedgerView) -> RuleResult:
    for ln in referenced:
        if ln.key in ledger.live_claims:
            return RuleResult("R-103", Outcome.HOLD, "R-103_DUPLICATE_CLAIM",
                              {"invoice": ln.invoice_no, "claim_id": ledger.live_claims[ln.key]},
                              _ev(ledger, [ln]))
        if ln.key in ledger.credited:
            return RuleResult("R-103", Outcome.HOLD, "R-103_ALREADY_CREDITED", {"invoice": ln.invoice_no},
                              _ev(ledger, [ln]))
    return RuleResult("R-103", Outcome.PASS, "R-103_PASS", {"checked": [ln.invoice_no for ln in referenced]},
                      _ev(ledger, referenced))


def r105_reconcile(claimed: int | None, counted: list[InvoiceLine], ledger: LedgerView,
                   explicit: bool) -> tuple[RuleResult, int, int]:
    invoiced = sum(ln.qty.value for ln in counted)
    credited = sum(ln.qty.value for ln in counted if ln.key in ledger.credited)
    already = 0 if explicit else ledger.already_claimed_qty
    available = max(invoiced - credited - already, 0)
    claimed = available if claimed is None else claimed
    eligible = min(claimed, available)
    excess = claimed - eligible
    params = {"claimed": claimed, "invoiced": invoiced, "credited": credited, "already_claimed": already,
              "available": available, "eligible": eligible, "excess": excess}
    ev = _ev(ledger, counted)
    if available == 0:
        return RuleResult("R-105", Outcome.HOLD, "R-105_NOTHING_AVAILABLE", params, ev), 0, claimed
    if excess > 0:
        return RuleResult("R-105", Outcome.HOLD, "R-105_OVER_CLAIM", params, ev), eligible, excess
    return RuleResult("R-105", Outcome.PASS, "R-105_PASS", params, ev), eligible, 0


def _applied_slab_evidence(scheme, qty):
    """Cite the slab line that was applied; fall back to every slab line if none matches."""
    slab_ev = scheme.field_evidence["slabs"]
    slab = scheme.slab_for(qty)
    if slab is None:
        return slab_ev
    hit = tuple(e for e in slab_ev if re.match(rf"\s*{slab.min_qty}\b", e.quote))
    return hit if len(hit) == 1 else slab_ev


def r102_entitlement(scheme: Scheme, eligible: int, ledger: LedgerView) -> tuple[RuleResult, Money]:
    cumulative = ledger.already_claimed_qty + eligible
    ev = _applied_slab_evidence(scheme, cumulative) + scheme.field_evidence["payout_basis"]
    amount = Money(round_paise((gross(scheme, cumulative) - ledger.already_entitled).amount))
    params = {"qty": eligible, "cumulative_qty": cumulative, "rate": rate(scheme, cumulative),
              "basis": scheme.payout_basis.value, "already_entitled": ledger.already_entitled, "amount": amount,
              "first_slab_min": scheme.slabs[0].min_qty}
    if eligible == 0:  # nothing reconciled (R-105 holds the line); no slab to apply
        return RuleResult("R-102", Outcome.PASS, "R-102_NO_QUANTITY", params, ev), Money(0)
    if scheme.tax_treatment is not None:
        return RuleResult("R-102", Outcome.HOLD, "R-102_TAX_UNCLEAR", params, ev), Money(0)
    if amount < 0:
        return RuleResult("R-102", Outcome.HOLD, "R-102_NEGATIVE_TRUE_UP", params, ev), Money(0)
    if cumulative < scheme.slabs[0].min_qty:
        params["short_by"] = scheme.slabs[0].min_qty - cumulative
        return RuleResult("R-102", Outcome.NOT_ELIGIBLE, "R-102_BELOW_MIN_SLAB", params, ev), Money(0)
    return RuleResult("R-102", Outcome.PASS, "R-102_PASS", params, ev), amount


def _ev(ledger: LedgerView, lines) -> tuple[EvidenceRef, ...]:
    return tuple(ledger.line_evidence[ln.key] for ln in lines if ln.key in ledger.line_evidence)


# ------------------------------------------------------------------ orchestration
def evaluate_line(scheme: Scheme, inp: LineInput, ledger: LedgerView) -> LineDecision:
    """Evaluate all rules (none short-circuits, RULES_SPEC §1) and derive the line decision."""
    all_lines = tuple(ln for ln in ledger.lines if ln.sku_code == inp.sku_code and ln.party_id == inp.party.id)
    referenced = [ln for ln in all_lines if ln.invoice_no in set(inp.invoice_refs)]
    results: list[RuleResult] = []

    results.append(r104_eligibility(scheme, inp.party, inp.sku_code))
    if inp.invoice_refs and not referenced:
        results.append(RuleResult("R-105", Outcome.HOLD, "R-105_INVOICE_NOT_IN_LEDGER",
                                  {"invoices": list(inp.invoice_refs)}))
        return LineDecision(LineDecisionKind.HOLD, results)
    results.append(r101_window(scheme, inp, referenced, all_lines))
    results.append(r103_duplicates(referenced, ledger))

    explicit = bool(referenced)
    counted = referenced if explicit else [ln for ln in all_lines if scheme.in_window(ln.invoice_date)]
    r105, eligible, excess = r105_reconcile(inp.claimed_qty, counted, ledger, explicit)
    results.append(r105)
    r102, amount = r102_entitlement(scheme, eligible, ledger)
    results.append(r102)

    if any(r.outcome is Outcome.NOT_ELIGIBLE for r in results):
        return LineDecision(LineDecisionKind.NOT_ELIGIBLE, results, eligible, excess, used_lines=tuple(counted))
    whole_line_hold = any(r.outcome is Outcome.HOLD for r in results
                          if not (r.code == "R-105_OVER_CLAIM" and eligible > 0))
    if whole_line_hold:
        return LineDecision(LineDecisionKind.HOLD, results, eligible, excess, Money(0), amount, tuple(counted))
    return LineDecision(LineDecisionKind.ELIGIBLE, results, eligible, excess, amount, Money(0), tuple(counted))


def claim_status(lines: list[LineDecision]) -> ClaimStatus:
    total = sum((d.amount for d in lines), Money(0))
    if total > 0:
        return ClaimStatus.PENDING_APPROVAL
    # RULES_SPEC §1: a NOT_ELIGIBLE line is never a hold, even if part of it was also unsupported by the books.
    if any(d.decision is LineDecisionKind.HOLD or (d.excess_qty and d.decision is not LineDecisionKind.NOT_ELIGIBLE)
           for d in lines):
        return ClaimStatus.ON_HOLD
    return ClaimStatus.NO_ENTITLEMENT


def approval_level(total: Money, senior_at: Money = SENIOR_APPROVAL_INR) -> ApprovalLevel:
    if total <= 0:
        return ApprovalLevel.NONE
    return ApprovalLevel.SENIOR if total >= senior_at else ApprovalLevel.STANDARD

