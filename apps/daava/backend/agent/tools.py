"""Typed Daava tools for local Ollama and scripted planners (DAAVA-053).

All monetary arithmetic stays strictly inside deterministic rules (`evaluate_line`).
No tool directly sends WhatsApp messages or approves payouts (`commits_money` waits for humans).
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from kit.tools import ToolRegistry

from ..engine.explain import build_explanations
from ..engine.pipeline import GLINER_LABELS, Daava
from ..ingestion.pdf import find_invoice_numbers
from ..matching.extract import detect_language, find_quantities
from ..matching.matcher import Outcome, decide
from ..matching.scheme import resolve_scheme
from ..messaging import guard, replies
from ..models.claim import Claim, ClaimLine, ClaimStatus
from ..models.erp import normalise_invoice_no
from ..models.evidence import sha256_hex
from ..models.message import Language
from ..models.money import Money
from ..models.schemas import ClaimDossier
from ..rules.engine import ApprovalLevel, LedgerView, LineInput, approval_level, claim_status, evaluate_line


def _parse_iso_date(raw: str) -> dt.date:
    return dt.date.fromisoformat(raw) if raw else dt.date(2026, 12, 2)


def _ledger_view(daava: Daava, party_id: str, sku_code: str) -> LedgerView:
    return daava._ledger_view(party_id, sku_code)  # noqa: SLF001 - shared deterministic ledger snapshot


def build_daava_tools(daava: Daava) -> ToolRegistry:
    """Register strictly typed inspection, matching, entitlement, dossier, and reply-draft tools."""
    reg = ToolRegistry()

    @reg.tool
    def inspect_circular(scheme_id: str = "") -> dict[str, Any]:
        """Inspect scheme circular rules, validity dates, SKUs, and slabs.

        Args:
            scheme_id: Optional circular ID; defaults to the first loaded scheme.
        """
        schemes = daava.world.schemes
        if not schemes:
            raise ValueError("no schemes loaded")
        scheme = schemes[scheme_id] if scheme_id else next(iter(schemes.values()))
        return {
            "id": scheme.id,
            "brand": scheme.brand,
            "title": scheme.title,
            "valid_from": scheme.valid_from.isoformat(),
            "valid_to": scheme.valid_to.isoformat(),
            "eligible_skus": sorted(scheme.eligible_skus),
            "regions": sorted(scheme.regions),
            "payout_basis": scheme.payout_basis.value,
            "slabs": [
                {"min_qty": s.min_qty, "max_qty": s.max_qty, "payout_per_unit": str(s.payout_per_unit.amount)}
                for s in scheme.slabs
            ],
        }

    @reg.tool
    def extract_message_fields(text: str) -> dict[str, Any]:
        """Detect language and extract deterministic quantities, invoice numbers, and SIE entity spans.

        Args:
            text: Raw inbound WhatsApp message text or voice transcript.
        """
        lang = detect_language(text)
        qtys = [{"cases": q.cases, "quote": q.quote} for q in find_quantities(text)]
        invoices = [{"invoice_no": inv, "quote": q} for inv, q in find_invoice_numbers(text)]
        spans = [
            {"label": sp.label, "text": sp.text}
            for sp in daava.sie.extract(text, GLINER_LABELS)
        ]
        return {
            "language": lang.value,
            "quantities": qtys,
            "invoices": invoices,
            "entity_spans": spans,
        }

    @reg.tool
    def match_party(text: str = "", sender_phone: str = "") -> dict[str, Any]:
        """Resolve retailer/party from WhatsApp sender number or fuzzy shop alias spans.

        Args:
            text: Inbound message text to match shop aliases against.
            sender_phone: Sender WhatsApp phone digits from Kapso event.
        """
        if sender_phone:
            party = daava.world.party_by_phone(sender_phone)
            if party is not None:
                return {
                    "outcome": Outcome.MATCH.value,
                    "party_id": party.id,
                    "party_name": party.name,
                    "matched_by": "phone",
                    "options": [],
                }
        dec = decide(daava.party_index, text, daava.policy)
        return {
            "outcome": dec.outcome.value,
            "party_id": dec.owner,
            "party_name": daava.world.parties[dec.owner].name if dec.owner else None,
            "matched_by": dec.reason,
            "options": list(dec.options),
        }

    @reg.tool
    def match_sku(text: str, extra_spans: list[str] | None = None) -> dict[str, Any]:
        """Match product mentions to the SKU catalogue using exact alias, BM25, and SIE dense similarity.

        Args:
            text: Claim message text.
            extra_spans: Optional product phrase spans from extract_message_fields.
        """
        names = {code: s.name for code, s in daava.world.skus.items()}
        dec = decide(
            daava.sku_index,
            text,
            daava.policy,
            extra_windows=list(extra_spans or []),
            names=names,
        )
        return {
            "outcome": dec.outcome.value,
            "sku_code": dec.owner,
            "sku_name": names[dec.owner] if dec.owner else None,
            "reason": dec.reason,
            "options": list(dec.options),
            "candidates": [
                {
                    "sku": c.owner,
                    "bge_m3_cosine": round(c.dense, 4),
                    "cosine_on_phrase": round(c.at_window, 4),
                }
                for c in dec.candidates[:3]
            ],
        }

    @reg.tool
    def resolve_claim_scheme(sku_code: str, party_id: str = "", claim_date: str = "") -> dict[str, Any]:
        """Determine the applicable trade scheme circular or abstain on overlapping ties.

        Args:
            sku_code: Matched SKU code.
            party_id: Matched party ID if known.
            claim_date: ISO claim receipt date YYYY-MM-DD.
        """
        party = daava.world.parties.get(party_id) if party_id else None
        inv_lines = daava.world.lines_for(party_id, sku_code) if party_id else ()
        res = resolve_scheme(
            daava.world.schemes.values(),
            sku_code=sku_code,
            party=party,
            invoice_lines=inv_lines,
            claim_date=_parse_iso_date(claim_date),
        )
        return {
            "outcome": res.outcome.value,
            "scheme_id": res.scheme.id if res.scheme else None,
            "candidates": [s.id for s in res.candidates],
            "reason": res.reason,
        }

    @reg.tool
    def compute_entitlement(
        party_id: str,
        sku_code: str,
        scheme_id: str,
        claimed_qty: int = 0,
        received_on: str = "",
        invoice_refs: list[str] | None = None,
    ) -> dict[str, Any]:
        """Run deterministic Decimal scheme rules R-101..R-105 against ERP ledger lines.

        Args:
            party_id: Verified retailer ID.
            sku_code: Verified SKU code.
            scheme_id: Resolved scheme circular ID.
            claimed_qty: Claimed case count (0 indicates ledger run / unspecified).
            received_on: ISO claim date YYYY-MM-DD.
            invoice_refs: Optional list of normalized invoice numbers.
        """
        party = daava.world.parties[party_id]
        scheme = daava.world.schemes[scheme_id]
        qty_arg = claimed_qty if claimed_qty > 0 else None
        refs = [normalise_invoice_no(str(r).split("#", 1)[0]) for r in (invoice_refs or [])]
        dec = evaluate_line(
            scheme,
            LineInput(party, sku_code, qty_arg, _parse_iso_date(received_on), refs),
            _ledger_view(daava, party_id, sku_code),
        )
        status = claim_status([dec])
        level = approval_level(dec.amount, daava.senior_at)
        return {
            "party_id": party_id,
            "sku_code": sku_code,
            "scheme_id": scheme_id,
            "claimed_qty": qty_arg,
            "received_on": _parse_iso_date(received_on).isoformat(),
            "invoice_refs": refs,
            "status": status.value,
            "decision": dec.decision.value,
            "approval_level": level.value if level is not ApprovalLevel.NONE else None,
            "eligible_qty": dec.eligible_qty,
            "excess_qty": dec.excess_qty,
            "amount": str(dec.amount.amount),
            "held_amount": str(dec.held_amount.amount),
            "reason_codes": list(dec.reason_codes),
            "invoice_lines": [ln.key for ln in dec.used_lines],
            "rules": [
                {
                    "rule": r.rule_id,
                    "outcome": r.outcome.value,
                    "code": r.code,
                    "evidence_quotes": [e.quote for e in r.evidence],
                }
                for r in dec.results
            ],
        }

    @reg.tool
    def build_claim_dossier(
        party_id: str,
        sku_code: str,
        scheme_id: str,
        claimed_qty: int = 0,
        received_on: str = "",
        invoice_refs: list[str] | None = None,
        lang: str = "en",
    ) -> dict[str, Any]:
        """Construct a schema-validated ClaimDossier with multilingual explanations and evidence refs.

        Args:
            party_id: Verified retailer ID.
            sku_code: Verified SKU code.
            scheme_id: Resolved scheme ID.
            claimed_qty: Claimed case count.
            received_on: ISO claim date YYYY-MM-DD.
            invoice_refs: Optional invoice numbers.
            lang: Target explanation language ('en', 'hi-Latn', or 'hi-Deva').
        """
        party = daava.world.parties[party_id]
        scheme = daava.world.schemes[scheme_id]
        rec_date = _parse_iso_date(received_on)
        qty_arg = claimed_qty if claimed_qty > 0 else None
        refs = [normalise_invoice_no(str(r).split("#", 1)[0]) for r in (invoice_refs or [])]
        dec = evaluate_line(
            scheme,
            LineInput(party, sku_code, qty_arg, rec_date, refs),
            _ledger_view(daava, party_id, sku_code),
        )
        ev = [daava.world.line_evidence[ln.key] for ln in dec.used_lines if ln.key in daava.world.line_evidence]
        if not ev:
            ev = [scheme.field_evidence["eligible_skus"][0]]
        line = ClaimLine(
            line_id="L1",
            sku_code=sku_code,
            claimed_qty=qty_arg,
            invoice_refs=refs,
            evidence=ev,
            eligible_qty=dec.eligible_qty,
            amount=dec.amount,
            held_amount=dec.held_amount,
            reason_codes=dec.reason_codes,
        )
        status = claim_status([dec])
        claim = Claim(id="C-PREVIEW", scheme_id=scheme.id, party_id=party_id, received_on=rec_date, lines=[line])
        language = Language(lang) if lang in {x.value for x in Language} else Language.EN
        dossier = daava._dossier(claim, dec, scheme, "agent tool", None, [], None, lang=language)  # noqa: SLF001
        dossier["status"] = status.value
        dossier["explanations"] = build_explanations(
            dec, scheme, claim, lang=language, sku_name=daava.world.skus[sku_code].name
        )
        ClaimDossier.model_validate(dossier)
        return dossier

    @reg.tool
    def draft_reply(
        kind: str,
        lang: str,
        party_id: str = "",
        sku_code: str = "",
        scheme_id: str = "",
        qty: int = 0,
        amount: str = "0",
        codes: str = "",
        options: str = "",
    ) -> dict[str, Any]:
        """Render a templated reply in the sender's language and run the fail-closed outbound guard.

        Args:
            kind: Template key ('pending', 'hold_other', 'no_entitlement', 'ask_unknown', 'ask_product').
            lang: Sender language ('en', 'hi-Latn', or 'hi-Deva').
            party_id: Party ID for shop name lookup.
            sku_code: SKU code for product name lookup.
            scheme_id: Scheme ID for title lookup.
            qty: Case quantity authorized in the dossier.
            amount: INR decimal string authorized in the dossier.
            codes: Reason codes comma string if held/ineligible.
            options: For 'ask_product': comma-separated candidate SKU codes from match_sku.
        """
        language = Language(lang) if lang in {x.value for x in Language} else Language.EN
        party_name = daava.world.parties[party_id].name if party_id in daava.world.parties else "Retailer"
        sku_name = daava.world.skus[sku_code].name if sku_code in daava.world.skus else sku_code
        scheme_title = daava.world.schemes[scheme_id].title if scheme_id in daava.world.schemes else "Trade Scheme"
        amt_money = Money(amount or "0")

        if kind == "ask_unknown":
            text = replies.render("ask_unknown", language, what=replies.what(codes or "product", language))
        elif kind == "hold_other":
            text = replies.render("hold_other", language, sku=sku_name, codes=codes or "REVIEW")
        elif kind == "no_entitlement":
            text = replies.render("no_entitlement", language, scheme=scheme_title, codes=codes or "NOT_ELIGIBLE")
        elif kind == "ask_product":
            raw = options or codes.split(":", 1)[-1]
            cand = [c.strip() for c in raw.split(",") if c.strip() in daava.world.skus]
            if len(cand) < 2:
                raise ValueError("ask_product needs at least two candidate SKU codes from match_sku in `options`")
            names = [daava.world.skus[c].name for c in cand]
            digit = next((w for w in names[0].split() if w.isdigit()), "1")
            text = replies.render("ask_product", language, phrase=replies.what("product", language), n=len(names),
                                  options=" / ".join(names),
                                  example=digit + (" wala" if language is not Language.EN else " g"))
            amt_money, qty = Money(0), 0
        elif kind == "pending":
            text = replies.render("pending", language, party=party_name, scheme=scheme_title,
                                  sku=sku_name, qty=qty, amount=amt_money)
        else:
            raise ValueError(f"unknown reply kind {kind!r}")

        verdict = guard.check(
            text,
            amounts={amt_money} if amt_money > 0 else set(),
            quantities={qty} if qty > 0 else set(),
            now=dt.datetime.now(dt.timezone.utc),
            sie=daava.sie,
            require_model=True,
        )
        return {
            "kind": kind,
            "language": language.value,
            "text": text,
            "guard_label": verdict.label.value,
            "guard_model": verdict.model,
            "served_by": verdict.served_by,
            "categories": list(verdict.categories),
            "sha256": sha256_hex(text),
        }

    @reg.tool
    def request_approval(party_id: str, sku_code: str, received_on: str = "") -> dict[str, Any]:
        """Queue an evaluated distributor claim for human approval (never self-approves payout).

        Args:
            party_id: Verified retailer ID.
            sku_code: Verified SKU code.
            received_on: ISO date YYYY-MM-DD.
        """
        as_of = dt.datetime.combine(_parse_iso_date(received_on), dt.time(10, 30), tzinfo=dt.timezone.utc)
        res = daava.run_distributor(party_id, sku_code, as_of=as_of)
        return {
            "claim_id": res.claim.id if res.claim else None,
            "status": res.status,
            "amount": res.dossier["amount"] if res.dossier else "0",
            "approval_level": res.dossier.get("approval_level") if res.dossier else None,
            "requires_human_approval": res.status == ClaimStatus.PENDING_APPROVAL.value,
        }

    return reg
