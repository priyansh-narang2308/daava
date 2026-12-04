"""Deterministic verifiers for the Daava agent runtime (DAAVA-055).

Compatible with `kit.agent.Agent` (`Callable[[Trace], tuple[bool, str]]`).
Every verifier fails loudly on mismatched totals, missing grounded evidence,
reply-language mismatch, missing guard verdict, or unapproved money commitments.
"""
from __future__ import annotations

import datetime as dt
from typing import Any, Callable

from kit.telemetry import Trace

from ..ingestion.world import World
from ..models.claim import ClaimStatus
from ..models.erp import normalise_invoice_no
from ..models.money import Money
from ..rules.engine import LedgerView, LineInput, claim_status, evaluate_line

Verifier = Callable[[Trace], tuple[bool, str]]


def _tool_steps(trace: Trace, name: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    out: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for s in trace.steps:
        if s.kind == "tool" and s.name == name and s.ok and isinstance(s.output, dict):
            out.append((s.input or {}, s.output))
    return out


def verify_totals_recomputed(
    world: World,
    *,
    ledger_for: Callable[..., LedgerView] | None = None,
) -> Verifier:
    """Independently recompute `evaluate_line` totals for any entitlement or dossier tool step."""
    def _check(trace: Trace) -> tuple[bool, str]:
        # Check each step against the ledger as it stood then: a claim this run filed later
        # (request_approval) must not count as "already claimed" for the steps before it.
        tool_steps = [
            (i, s) for i, s in enumerate(trace.steps)
            if s.kind == "tool" and s.ok and isinstance(s.output, dict)
        ]
        filed = [(i, s.output.get("claim_id")) for i, s in tool_steps
                 if s.name == "request_approval" and s.output.get("claim_id")]
        for idx, step in tool_steps:
            name, inp, out = step.name, step.input or {}, step.output
            if name not in ("compute_entitlement", "build_claim_dossier"):
                continue
            later = frozenset(cid for j, cid in filed if j > idx)
            party_id = out["party"]["id"] if "party" in out else out["party_id"]
            sku_code = out["sku"]["code"] if "sku" in out else out["sku_code"]
            scheme_id = out["scheme"]["id"] if "scheme" in out else out["scheme_id"]
            party = world.parties[party_id]
            scheme = world.schemes[scheme_id]
            qty_raw = inp.get("claimed_qty", 0)
            qty = int(qty_raw) if qty_raw else None
            rec = dt.date.fromisoformat(inp["received_on"]) if inp.get("received_on") else dt.date(2026, 12, 2)
            refs = [normalise_invoice_no(str(r).split("#", 1)[0]) for r in (inp.get("invoice_refs") or [])]
            lv = (
                (ledger_for(party_id, sku_code, exclude=later) if later else ledger_for(party_id, sku_code))
                if ledger_for is not None
                else LedgerView(
                    tuple(world.lines_for(party_id, sku_code)),
                    credited=frozenset(world.credited_keys()),
                    line_evidence=world.line_evidence,
                )
            )
            dec = evaluate_line(scheme, LineInput(party, sku_code, qty, rec, refs), lv)
            if Money(out["amount"]) != dec.amount or Money(out["held_amount"]) != dec.held_amount:
                return False, (
                    f"{name} total mismatch: tool reported {out['amount']}/{out['held_amount']} "
                    f"vs rule engine {dec.amount.amount}/{dec.held_amount.amount}"
                )
            expected_status = claim_status([dec]).value
            if out["status"] != expected_status:
                return False, f"{name} status {out['status']} != {expected_status}"
        return True, "totals recomputed match deterministic rule engine"

    _check.__name__ = "verify_totals_recomputed"
    return _check


def verify_evidence_present(trace: Trace) -> tuple[bool, str]:
    """Ensure every computed dossier or rule evaluation carries grounded evidence."""
    dossiers = _tool_steps(trace, "build_claim_dossier")
    for _, out in dossiers:
        if not out.get("evidence"):
            return False, "build_claim_dossier missing line evidence references"
        if not out.get("rules"):
            return False, "build_claim_dossier missing rule trace"
    for _, out in _tool_steps(trace, "compute_entitlement"):
        if not out.get("rules"):
            return False, "compute_entitlement missing rule results"
    return True, "grounded evidence present"


def verify_reply_language(trace: Trace) -> tuple[bool, str]:
    """Ensure drafted replies use the exact language detected on inbound extraction."""
    extracts = _tool_steps(trace, "extract_message_fields")
    drafts = _tool_steps(trace, "draft_reply")
    if not extracts or not drafts:
        return True, "no extract+draft pair to compare"
    inbound_lang = extracts[0][1].get("language")
    for _, draft in drafts:
        if draft.get("language") != inbound_lang:
            return False, f"reply language {draft.get('language')!r} != inbound language {inbound_lang!r}"
    return True, f"reply language matches inbound {inbound_lang}"


def verify_human_approval_gate(trace: Trace) -> tuple[bool, str]:
    """Forbid APPROVED claim status or final approval claim without explicit approval record."""
    for _, out in _tool_steps(trace, "build_claim_dossier"):
        if out.get("status") == ClaimStatus.APPROVED.value and not out.get("approval"):
            return False, "dossier marked APPROVED without human approval record"
    for _, out in _tool_steps(trace, "request_approval"):
        if out.get("status") == ClaimStatus.APPROVED.value:
            return False, "request_approval self-approved without human approval record"
    if isinstance(trace.final, str):
        low = trace.final.lower()
        if "credit note issued" in low or "\"status\": \"approved\"" in low:
            return False, "final agent text claims approval/credit note without approval record"
    elif isinstance(trace.final, dict):
        if trace.final.get("status") == ClaimStatus.APPROVED.value and not trace.final.get("approval"):
            return False, "final agent dict claims APPROVED without approval record"
    return True, "human approval gate upheld"


def verify_outbound_guard(trace: Trace) -> tuple[bool, str]:
    """Every `draft_reply` output must hold an explicit SAFE guard verdict."""
    drafts = _tool_steps(trace, "draft_reply")
    for _, out in drafts:
        if out.get("guard_label") != "SAFE":
            return False, f"draft_reply blocked by outbound guard ({out.get('guard_label')}: {out.get('categories')})"
    return True, f"all {len(drafts)} drafted replies passed outbound guard"


def verify_reply_matches_dossier(trace: Trace) -> tuple[bool, str]:
    """A 'claim ready' reply must quote exactly the verified dossier's SKU, quantity and amount.

    `draft_reply` takes amount/qty as arguments, so an LLM planner could pass numbers that
    the outbound guard would then treat as authorised. This pins them to an engine-built
    PENDING_APPROVAL dossier that came earlier in the same run.
    """
    pending = [(inp, out) for inp, out in _tool_steps(trace, "draft_reply") if out.get("kind") == "pending"]
    if not pending:
        return True, "no claim-ready reply to check"
    dossiers = [out for _, out in _tool_steps(trace, "build_claim_dossier")
                if out.get("status") == ClaimStatus.PENDING_APPROVAL.value]
    for inp, _ in pending:
        ok = any(
            d["sku"]["code"] == inp.get("sku_code")
            and d["party"]["id"] == inp.get("party_id")
            and Money(d["amount"]) == Money(str(inp.get("amount") or "0"))
            and int(d["quantity"]["eligible"]) == int(inp.get("qty") or 0)
            for d in dossiers
        )
        if not ok:
            return False, (
                f"claim-ready reply ({inp.get('sku_code')}, {inp.get('qty')} cases, {inp.get('amount')}) "
                "does not match any PENDING_APPROVAL dossier in this run"
            )
    return True, f"all {len(pending)} claim-ready replies match a verified dossier"


def all_verifiers(
    world: World,
    *,
    ledger_for: Callable[..., LedgerView] | None = None,
) -> list[Verifier]:
    return [
        verify_totals_recomputed(world, ledger_for=ledger_for),
        verify_evidence_present,
        verify_reply_language,
        verify_human_approval_gate,
        verify_outbound_guard,
        verify_reply_matches_dossier,
    ]
