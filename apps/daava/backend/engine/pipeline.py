"""Claim pipeline (slim DAAVA-056, with DAAVA-057 clarification and DAAVA-058 dossier).

    Kapso webhook → InboundMessage → perception (SIE) → rules (deterministic)
                  → claim + dossier → reply → guard → dry-run outbox

Perception, per message:
* SIE GLiNER (`extract`) proposes the shop name and product phrase as spans;
* SIE bge-m3 (`encode`) matches phrases to catalogue / party aliases across scripts;
* SIE Qwen3 reranker (`score`) votes on the leading candidates;
* the sender's WhatsApp number (Kapso `from`) identifies a known retailer directly.
Everything after perception is deterministic: quantities, invoice numbers,
rules, money, status, reply text and guard. When perception is unsure the
agent asks instead of guessing, and remembers the question for the next message.
"""
from __future__ import annotations

import datetime as dt
import itertools
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol

from ..ingestion.image import ImageOcrResult, InvalidImageError, OcrUnavailableError, extract_image_text
from ..ingestion.pdf import NoTextLayer, find_invoice_numbers, pdf_pages
from ..ingestion.voice import resolve_voice
from ..ingestion.world import World
from ..matching.extract import detect_language, find_quantities
from ..matching.index import EntityIndex
from ..matching.matcher import Decision, Outcome, Policy, decide, resolve_choice
from ..matching.scheme import SchemeResolution, resolve_scheme
from ..messaging import guard, replies
from ..messaging.outbox import DryRunOutbox
from ..models.claim import Actor, ActorKind, Claim, ClaimLine, ClaimStatus
from ..models.erp import normalise_invoice_no
from ..models.evidence import EvidenceRef, Provenance, Source, sha256_hex
from ..models.message import InboundMessage, Language, MessageFormat, OutboundMessage, Sender
from ..models.money import Money
from ..rules.engine import (SENIOR_APPROVAL_INR, ApprovalLevel, LedgerView, LineDecision, LineInput,
                            approval_level, claim_status, evaluate_line)
from ..sie.client import Perception
from ..store.db import DaavaStore
from .explain import build_explanations
from .trace import build_claim_trace, redact_value

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SYSTEM = Actor(kind=ActorKind.SYSTEM, id="daava-pipeline")
LIVE_STATUSES = {ClaimStatus.PENDING_APPROVAL, ClaimStatus.APPROVED, ClaimStatus.SUBMITTED}
GLINER_LABELS = ["shop name", "person", "product"]


class MediaStore(Protocol):
    def fetch(self, url: str) -> bytes: ...


@dataclass
class Pending:
    """An open question to a sender (DAAVA-057)."""

    party_id: str
    options: dict[str, str]            # sku code -> display name
    qty: int | None
    invoice_refs: tuple[str, ...]
    language: Language
    phrase: str
    source_message_id: str
    source_text: str


@dataclass
class Result:
    status: str                         # claim status, or IGNORED / ASKED
    reply: OutboundMessage | None
    claim: Claim | None = None
    dossier: dict | None = None
    steps: list[dict] = field(default_factory=list)


class Daava:
    def __init__(self, world: World, sie: Perception, *, policy: Policy | None = None,
                 outbox: DryRunOutbox | None = None, media: MediaStore | None = None,
                 senior_at: Money = SENIOR_APPROVAL_INR, use_rerank: bool = False,
                 store: DaavaStore | None = None, ocr: Callable[[bytes], ImageOcrResult] | None = None,
                 guard_model: Perception | None = None):
        self.world, self.sie, self.policy = world, sie, policy or Policy()
        self.ocr = ocr  # optional photo OCR engine (SIE Serverless); local Tesseract is the fallback
        self.guard_model = guard_model  # optional guard model (SIE Serverless Qwen3Guard); default: self.sie gliguard
        self.outbox = outbox or DryRunOutbox()
        self.media = media
        self.senior_at = senior_at
        self.store = store
        self._lock = threading.RLock()
        t0 = time.perf_counter()
        self.sku_index = EntityIndex([(c, t) for c, s in world.skus.items() for t in s.search_texts], sie,
                                     use_rerank=use_rerank)
        self.party_index = EntityIndex([(p, t) for p, x in world.parties.items() for t in x.search_texts], sie,
                                       use_rerank=False)
        self.index_ms = round((time.perf_counter() - t0) * 1000, 1)
        if store is not None:
            loaded = store.load_state(world)
            self.claims = loaded["claims"]
            self.dossiers = loaded["dossiers"]
            self.decisions = loaded["decisions"]
            self.pending = loaded["pending"]
            self.traces = loaded["traces"]
            self.activity = loaded["activity"]
            self.outbox.sent.extend(loaded["outbox_sent"])
            self.outbox.held.extend(loaded["outbox_held"])
            self._ids = itertools.count(loaded["next_claim_seq"])
            self._out_ids = itertools.count(loaded["next_out_seq"])
        else:
            self.claims: dict[str, Claim] = {}
            self.dossiers: dict[str, dict] = {}
            self.decisions: dict[str, list[LineDecision]] = {}
            self.pending: dict[str, Pending] = {}
            self.traces: dict[str, list[dict]] = {}
            self.activity: list[dict] = []
            self._ids = itertools.count(1)
            self._out_ids = itertools.count(1)

    def reset(self) -> None:
        """Clear runtime claims, dossiers, pending clarifications, traces, and outbox (DAAVA-070)."""
        with self._lock:
            self.claims.clear()
            self.dossiers.clear()
            self.decisions.clear()
            self.pending.clear()
            self.traces.clear()
            self.activity.clear()
            self._ids = itertools.count(1)
            self._out_ids = itertools.count(1)
            self.outbox.sent.clear()
            self.outbox.held.clear()
            if hasattr(self.sie, "calls") and isinstance(self.sie.calls, list):
                self.sie.calls.clear()
            if self.store is not None:
                self.store.reset_demo_state()

    def claim_trace(self, claim_id: str) -> dict:
        """Return PII-redacted execution trace and audit history for one claim (DAAVA-065)."""
        with self._lock:
            return build_claim_trace(
                self.claims[claim_id],
                self.traces.get(claim_id, []),
                self.outbox.sent,
                self.outbox.held,
            )

    def _record_activity(self, *, kind: str, status: str, sender: str, text: str,
                         at: dt.datetime, claim_id: str | None = None,
                         steps: list[dict] | None = None,
                         reply: OutboundMessage | None = None) -> None:
        entry = {
            "at": at.isoformat(),
            "kind": kind,
            "status": status,
            "sender": redact_value(sender),
            "excerpt": redact_value(text[:160]),
            "claim_id": claim_id,
            "reply_status": reply.status.value if reply else None,
            "guard_label": reply.guard.label.value if reply and reply.guard else None,
            "steps": redact_value(steps or []),
        }
        self.activity.append(entry)
        if self.store is not None:
            self.store.append_activity(entry)

    # ------------------------------------------------------------------ inbound
    def handle(self, msg: InboundMessage) -> Result:
        with self._lock:
            steps: list[dict] = []
            n_calls = len(self.sie.calls)
            res: Result | None = None
            try:
                res = self._handle(msg, steps)
                return res
            finally:
                steps.append({"step": "sie_calls", "calls": [
                    {"job": c.job, "model": c.model, "served_by": c.served_by, "ms": c.ms, "items": c.n_items, "credits": 0}
                    for c in self.sie.calls[n_calls:]]})
                if res and res.claim:
                    self.traces[res.claim.id] = steps
                if self.store is not None:
                    self.store.record_inbound_message(msg, status=res.status if res else "ERROR")
                    if res and res.claim and res.dossier is not None:
                        self.store.save_claim(
                            res.claim,
                            res.dossier,
                            steps,
                            self.decisions[res.claim.id][0],
                            updated_at=msg.received_at,
                        )
                self._record_activity(
                    kind=f"whatsapp:{msg.format.value}",
                    status=res.status if res else "ERROR",
                    sender=msg.sender.masked,
                    text=msg.text or msg.caption or "",
                    at=msg.received_at,
                    claim_id=res.claim.id if res and res.claim else None,
                    steps=steps,
                    reply=res.reply if res else None,
                )

    def _handle(self, msg: InboundMessage, steps: list[dict]) -> Result:
        if not msg.should_process:
            steps.append({"step": "ignored", "why": "history_sync replay"})
            return Result("IGNORED", None, steps=steps)
        text = msg.text or msg.caption or ""
        voice_prov: Provenance | None = None
        if msg.format is MessageFormat.VOICE:
            vr = resolve_voice(msg, self.sie, self.media)
            steps.append({"step": "voice", "source": vr.source.value if vr.source else None,
                          "duration_ms": vr.duration_ms, "sha256": vr.sha256, "error": vr.error})
            if not vr.text:
                return self._ask(msg, Language.EN, "voice", steps)
            text = vr.text
            voice_prov = vr.provenance

        lang = detect_language(text) if text else Language.EN
        steps.append({"step": "language", "language": lang.value, "script": msg.script})

        # follow-up to an open question
        phone = msg.sender.phone or ""
        if phone in self.pending and text:
            return self._answer(msg, text, steps)

        # attachments: invoice numbers from a PDF (Kapso media URL lives 5 minutes)
        invoice_refs = [normalise_invoice_no(r) for r, _ in find_invoice_numbers(text)]
        attachment: tuple[str, str] | None = None
        if msg.format is MessageFormat.PDF:
            if msg.media_expired(msg.received_at) or not (self.media and msg.raw.media_url):
                return self._ask(msg, lang, "media", steps)
            try:
                pdf_text = "\n".join(pdf_pages(self.media.fetch(msg.raw.media_url)))
            except (NoTextLayer, FileNotFoundError, TimeoutError, ValueError, OSError, RuntimeError):
                return self._ask(msg, lang, "media", steps)
            attachment = (f"{msg.raw.doc_id}.pdf", pdf_text)
            found = find_invoice_numbers(pdf_text)
            invoice_refs += [r for r, _ in found]
            steps.append({"step": "pdf", "invoices": [r for r, _ in found]})
        elif msg.format is MessageFormat.IMAGE:
            if msg.media_expired(msg.received_at) or not (self.media and msg.raw.media_url):
                return self._ask(msg, lang, "media", steps)
            try:
                img_bytes = self.media.fetch(msg.raw.media_url)
                ocr = self._read_photo(img_bytes, steps)
            except (InvalidImageError, OcrUnavailableError, FileNotFoundError, TimeoutError, ValueError, OSError, RuntimeError):
                return self._ask(msg, lang, "media", steps)
            if not ocr.text and not text:
                return self._ask(msg, lang, "media", steps)
            attachment = (f"{msg.raw.doc_id}:ocr", ocr.text)
            text = f"{text}\n{ocr.text}".strip() if text else ocr.text
            lang = detect_language(text)
            invoice_refs += [r for r, _ in ocr.invoices]
            steps.append({"step": "image_ocr", "engine": ocr.engine, "sha256": ocr.sha256,
                          "invoices": [r for r, _ in ocr.invoices]})

        # SIE GLiNER: candidate spans for shop and product
        spans = self.sie.extract(text, GLINER_LABELS) if text else []
        steps.append({"step": "sie_extract", "spans": [(e.label, e.text, round(e.score, 3)) for e in spans]})
        product_windows = [e.text for e in spans if e.label == "product"]
        shop_windows = [e.text for e in spans if e.label in ("shop name", "person")]

        party_id, party_how = self._party(msg, text, shop_windows, steps)
        if party_id is None:
            return self._ask(msg, lang, "shop", steps)

        qtys = find_quantities(text)
        qty = qtys[0].cases if len(qtys) == 1 else None
        steps.append({"step": "quantity", "found": [(q.cases, q.quote) for q in qtys]})

        sku_decision = decide(self.sku_index, text, self.policy, extra_windows=product_windows,
                              names={c: k.name for c, k in self.world.skus.items()})
        steps.append(_decision_step("sku_match", sku_decision))
        sku = sku_decision.owner
        if sku_decision.outcome is Outcome.AMBIGUOUS:
            sku = self._ledger_tiebreak(party_id, sku_decision.options, steps)
            if sku is None:
                phrase = sku_decision.top.window if sku_decision.top else text
                options = {o: self.world.skus[o].name for o in sku_decision.options}
                self.pending[phone] = Pending(party_id, options, qty, tuple(invoice_refs), lang, phrase, msg.id, text)
                if self.store is not None:
                    self.store.save_pending(self.pending[phone], phone, at=msg.received_at)
                return self._ask_product(msg, lang, phrase, options, steps)
        if sku is None:
            return self._ask(msg, lang, "product", steps)
        if qty is None and not invoice_refs:
            return self._ask(msg, lang, "quantity", steps)
        return self._evaluate(msg, text, lang, party_id, party_how, sku, sku_decision, qty, tuple(invoice_refs),
                              attachment, steps, voice_prov=voice_prov)

    def _read_photo(self, data: bytes, steps: list[dict]) -> ImageOcrResult:
        """SIE OCR when configured; local Tesseract if it is off, fails or its budget is used up."""
        if self.ocr is not None:
            try:
                return self.ocr(data)
            except (OcrUnavailableError, InvalidImageError) as e:
                steps.append({"step": "image_ocr_fallback", "reason": str(e)[:160]})
        return extract_image_text(data)

    def _answer(self, msg: InboundMessage, text: str, steps: list[dict]) -> Result:
        p = self.pending[msg.sender.phone]
        choice = resolve_choice(text, p.options)
        if choice is None:  # try the embedding, restricted to the offered options
            d = decide(self.sku_index, text, self.policy, restrict_to=list(p.options))
            steps.append(_decision_step("clarification_match", d))
            choice = d.owner if d.outcome is Outcome.MATCH else None
        steps.append({"step": "clarification", "answer": text, "choice": choice})
        if choice is None:
            return self._ask_product(msg, p.language, p.phrase, p.options, steps)
        del self.pending[msg.sender.phone]
        if self.store is not None:
            self.store.delete_pending(msg.sender.phone)
        merged = f"{p.source_text}\n{text}"
        return self._evaluate(msg, merged, p.language, p.party_id, "sender phone", choice, None, p.qty,
                              p.invoice_refs, None, steps, answered=(p.source_message_id, text))

    # ------------------------------------------------------------------ perception helpers
    def _party(self, msg, text, windows, steps) -> tuple[str | None, str]:
        by_phone = self.world.party_by_phone(msg.sender.phone)
        d = decide(self.party_index, text, self.policy, extra_windows=windows) if text else None
        if d:
            steps.append(_decision_step("party_match", d))
        if by_phone:
            if d and d.outcome is Outcome.MATCH and d.owner != by_phone.id:
                steps.append({"step": "party_conflict", "phone": by_phone.id, "text": d.owner})
            return by_phone.id, "sender phone"
        if d and d.outcome is Outcome.MATCH:
            return d.owner, "message text"
        return None, ""

    def _ledger_tiebreak(self, party_id, options, steps) -> str | None:
        """[ours] If exactly one tied product has in-window invoices for this retailer, the books decide."""
        supported = [o for o in options if any(
            any(s.in_window(ln.invoice_date) for s in self.world.schemes.values())
            for ln in self.world.lines_for(party_id, o))]
        steps.append({"step": "ledger_tiebreak", "options": options, "supported": supported})
        return supported[0] if len(supported) == 1 else None

    # ------------------------------------------------------------------ rules + claim
    def _scheme_for(self, sku: str, *, party=None, claim_date: dt.date | None = None) -> SchemeResolution:
        inv_lines = self.world.lines_for(party.id, sku) if party is not None else ()
        return resolve_scheme(
            self.world.schemes.values(),
            sku_code=sku,
            party=party,
            invoice_lines=inv_lines,
            claim_date=claim_date,
        )

    def _ledger_view(self, party_id: str, sku: str, exclude: frozenset[str] = frozenset()) -> LedgerView:
        live, qty, entitled = {}, 0, Money(0)
        for cid, claim in self.claims.items():
            if cid in exclude or claim.status not in LIVE_STATUSES or claim.party_id != party_id:
                continue
            for line, dec in zip(claim.lines, self.decisions.get(cid, [])):
                if line.sku_code != sku:
                    continue
                for ln in dec.used_lines:
                    live[ln.key] = cid
                qty += dec.eligible_qty
                entitled = entitled + (line.amount or Money(0))
        return LedgerView(tuple(self.world.lines_for(party_id, sku)), credited=frozenset(self.world.credited_keys()),
                          live_claims=live, already_claimed_qty=qty, already_entitled=entitled,
                          line_evidence=self.world.line_evidence)

    def _evaluate(self, msg, text, lang, party_id, party_how, sku, sku_decision, qty, refs, attachment, steps,
                  answered=None, voice_prov: Provenance | None = None) -> Result:
        party = self.world.parties[party_id]
        received = msg.received_at.astimezone(IST).date()
        scheme_res = self._scheme_for(sku, party=party, claim_date=received)
        if scheme_res.scheme is None:
            steps.append({"step": "scheme_abstain", "reason": scheme_res.reason,
                          "candidates": [s.id for s in scheme_res.candidates]})
            return self._ask(msg, lang, "scheme", steps)
        scheme = scheme_res.scheme
        dec = evaluate_line(scheme, LineInput(party, sku, qty, received, refs), self._ledger_view(party_id, sku))
        steps.append({"step": "rules", "scheme": scheme.id, "decision": dec.decision.value,
                      "results": [(r.rule_id, r.outcome.value, r.code) for r in dec.results]})

        evidence = self._message_evidence(msg, text, sku_decision, qty, voice_prov=voice_prov)
        if attachment:
            doc_id, body = attachment
            for _, quote in find_invoice_numbers(body):
                evidence.append(EvidenceRef.from_text(doc_id, body, quote, page=1))
        evidence += [self.world.line_evidence[ln.key] for ln in dec.used_lines if ln.key in self.world.line_evidence]
        claim_id = f"C-{next(self._ids):04d}"
        line = ClaimLine(line_id="L1", sku_code=sku, claimed_qty=qty, invoice_refs=list(refs), evidence=evidence,
                         eligible_qty=dec.eligible_qty, amount=dec.amount, held_amount=dec.held_amount,
                         reason_codes=dec.reason_codes)
        claim = Claim(id=claim_id, scheme_id=scheme.id, party_id=party_id, received_on=received, lines=[line],
                      source_message_ids=[msg.id])
        status = claim_status([dec])
        claim.transition(status, SYSTEM, ", ".join(dec.reason_codes) or "all rules passed", at=msg.received_at)
        self.claims[claim_id], self.decisions[claim_id] = claim, [dec]
        dossier = self._dossier(claim, dec, scheme, party_how, sku_decision, steps, answered, lang=lang)
        self.dossiers[claim_id] = dossier
        self.traces[claim_id] = steps

        sku_name = self.world.skus[sku].name
        if status is ClaimStatus.PENDING_APPROVAL:
            text_out = replies.render("pending", lang, party=party.name, scheme=scheme.title, sku=sku_name,
                                      qty=dec.eligible_qty, amount=dec.amount)
        elif status is ClaimStatus.ON_HOLD and "R-101_DATE_EXPIRED" in dec.reason_codes:
            r = next(r for r in dec.results if r.code == "R-101_DATE_EXPIRED")
            text_out = replies.render("hold_date", lang, qty=qty or dec.eligible_qty, sku=sku_name,
                                      invoice=r.params["invoice"], invoice_date=_d(r.params["invoice_date"]),
                                      valid_to=_d(r.params["valid_to"]), quote=r.evidence[-1].quote)
        elif status is ClaimStatus.ON_HOLD:
            text_out = replies.render("hold_other", lang, sku=sku_name, codes=", ".join(dec.reason_codes))
        else:
            text_out = replies.render("no_entitlement", lang, scheme=scheme.title, codes=", ".join(dec.reason_codes))
        reply = self._send(msg.sender, lang, text_out, claim_id=claim_id, in_reply_to=msg.id,
                           amounts={dec.amount, dec.held_amount}, quantities={dec.eligible_qty, qty or 0},
                           now=msg.received_at)
        return Result(status.value, reply, claim, dossier, steps)

    def run_distributor(self, party_id: str, sku: str, *, as_of: dt.datetime) -> Result:
        """Distributor-initiated run over the ledger (DEMO case 5): claim everything available."""
        with self._lock:
            steps: list[dict] = [{"step": "distributor_run", "party": party_id, "sku": sku}]
            party = self.world.parties[party_id]
            as_of_date = as_of.astimezone(IST).date()
            scheme_res = self._scheme_for(sku, party=party, claim_date=as_of_date)
            if scheme_res.scheme is None:
                raise ValueError(scheme_res.reason)
            scheme = scheme_res.scheme
            dec = evaluate_line(scheme, LineInput(party, sku, None, as_of_date),
                                self._ledger_view(party_id, sku))
            evidence = [self.world.line_evidence[ln.key] for ln in dec.used_lines]
            claim_id = f"C-{next(self._ids):04d}"
            claim = Claim(id=claim_id, scheme_id=scheme.id, party_id=party_id, received_on=as_of.astimezone(IST).date(),
                          lines=[ClaimLine(line_id="L1", sku_code=sku, claimed_qty=None, evidence=evidence,
                                           eligible_qty=dec.eligible_qty, amount=dec.amount,
                                           held_amount=dec.held_amount, reason_codes=dec.reason_codes)])
            status = claim_status([dec])
            when = as_of if as_of.tzinfo else as_of.replace(tzinfo=dt.timezone.utc)
            claim.transition(status, SYSTEM, ", ".join(dec.reason_codes) or "all rules passed", at=when)
            self.claims[claim_id], self.decisions[claim_id] = claim, [dec]
            steps.append({"step": "sie_calls", "calls": []})
            dossier = self._dossier(claim, dec, scheme, "distributor run", None, steps, None)
            self.dossiers[claim_id] = dossier
            self.traces[claim_id] = steps
            if self.store is not None:
                self.store.save_claim(claim, dossier, steps, dec, updated_at=when)
            self._record_activity(
                kind="ledger_run",
                status=status.value,
                sender=party.id,
                text=f"Distributor ledger run: {party.name} / {sku}",
                at=when,
                claim_id=claim_id,
                steps=steps,
            )
            return Result(status.value, None, claim, dossier, steps)

    def approve(self, claim_id: str, approver_id: str, approval_id: str, *, now: dt.datetime) -> Result:
        """A named person approves the exact dossier version; only then may a money message go out."""
        with self._lock:
            claim = self.claims[claim_id]
            claim.transition(ClaimStatus.APPROVED, Actor(kind=ActorKind.HUMAN, id=approver_id), "approved in console",
                             approval_id=approval_id, dossier_version=claim.version, at=now)
            party = self.world.parties[claim.party_id]
            dec = self.decisions[claim_id][0]
            scheme = self.world.schemes[claim.scheme_id]
            # Answer the person who raised the claim, in their language (falls back to the shop's own number, English).
            first = next((m for m in [*self.outbox.sent, *self.outbox.held] if m.claim_id == claim_id), None)
            lang = first.language if first else Language.EN
            to = first.to if first and first.to.phone else Sender(phone=party.phone, party_id=party.id)
            text = replies.render("approved", lang, scheme=scheme.title, amount=dec.amount,
                                  qty=dec.eligible_qty, approval=approval_id)
            reply = self._send(to, lang, text, claim_id=claim_id,
                               in_reply_to=None, amounts={dec.amount}, quantities={dec.eligible_qty},
                               commits_money=True, approval_id=approval_id, now=now)
            self.dossiers[claim_id]["status"] = claim.status.value
            self.dossiers[claim_id]["approval"] = {"approval_id": approval_id, "approver": approver_id,
                                                   "dossier_version": claim.version, "at": now.isoformat()}
            self.traces.setdefault(claim_id, []).append({
                "step": "human_approval", "approver": approver_id, "approval_id": approval_id,
                "dossier_version": claim.version, "at": now.isoformat(),
            })
            if self.store is not None:
                self.store.save_approval(
                    claim,
                    self.dossiers[claim_id],
                    self.traces[claim_id],
                    action="APPROVED",
                    approver_id=approver_id,
                    approval_id=approval_id,
                    reason="approved in console",
                    at=now,
                )
            self._record_activity(
                kind="human_approval", status=claim.status.value, sender=approver_id,
                text=f"Approved {claim_id} (ref {approval_id})", at=now, claim_id=claim_id, reply=reply,
            )
            return Result(claim.status.value, reply, claim, self.dossiers[claim_id])

    def reject(self, claim_id: str, approver_id: str, reason: str, *, now: dt.datetime) -> Result:
        """A named person rejects a pending or held claim with an explicit reason (DAAVA-068)."""
        with self._lock:
            claim = self.claims[claim_id]
            clean_reason = reason.strip()
            claim.transition(ClaimStatus.REJECTED, Actor(kind=ActorKind.HUMAN, id=approver_id), clean_reason, at=now)
            party = self.world.parties[claim.party_id]
            scheme = self.world.schemes[claim.scheme_id]
            sku_name = self.world.skus[claim.lines[0].sku_code].name
            text = replies.render("rejected", Language.EN, scheme=scheme.title, claim_id=claim_id, sku=sku_name)
            reply = self._send(Sender(phone=party.phone, party_id=party.id), Language.EN, text, claim_id=claim_id,
                               in_reply_to=None, amounts=set(), quantities=set(), commits_money=False, now=now)
            self.dossiers[claim_id]["status"] = claim.status.value
            self.dossiers[claim_id]["rejection"] = {"approver": approver_id, "reason": redact_value(clean_reason),
                                                    "dossier_version": claim.version, "at": now.isoformat()}
            self.traces.setdefault(claim_id, []).append({
                "step": "human_rejection", "approver": approver_id, "reason": redact_value(clean_reason),
                "dossier_version": claim.version, "at": now.isoformat(),
            })
            if self.store is not None:
                self.store.save_approval(
                    claim,
                    self.dossiers[claim_id],
                    self.traces[claim_id],
                    action="REJECTED",
                    approver_id=approver_id,
                    approval_id=None,
                    reason=redact_value(clean_reason),
                    at=now,
                )
            self._record_activity(
                kind="human_rejection", status=claim.status.value, sender=approver_id,
                text=f"Rejected {claim_id}: {clean_reason}", at=now, claim_id=claim_id, reply=reply,
            )
            return Result(claim.status.value, reply, claim, self.dossiers[claim_id])

    # ------------------------------------------------------------------ replies
    def _ask_product(self, msg, lang, phrase, options, steps) -> Result:
        names = list(options.values())
        example = next((w for w in names[0].split() if w.isdigit()), "1") + (" wala" if lang is not Language.EN else " g")
        text = replies.render("ask_product", lang, phrase=phrase, n=len(names), options=" / ".join(names),
                              example=example)
        reply = self._send(msg.sender, lang, text, in_reply_to=msg.id, amounts=set(), quantities=set(),
                           now=msg.received_at)
        steps.append({"step": "asked", "options": list(options)})
        return Result(ClaimStatus.NEEDS_CLARIFICATION.value, reply, steps=steps)

    def _ask(self, msg, lang, what, steps) -> Result:
        text = replies.render("ask_unknown", lang, what=replies.what(what, lang))
        reply = self._send(msg.sender, lang, text, in_reply_to=msg.id, amounts=set(), quantities=set(),
                           now=msg.received_at)
        steps.append({"step": "asked", "what": what})
        return Result("ASKED", reply, steps=steps)

    def _send(self, to, lang, text, *, amounts, quantities, claim_id=None, in_reply_to=None, commits_money=False,
              approval_id=None, now=None) -> OutboundMessage:
        now = now or dt.datetime.now(dt.timezone.utc)
        out = OutboundMessage(id=f"out-{next(self._out_ids):04d}", to=to, language=lang, text=text, claim_id=claim_id,
                              in_reply_to=in_reply_to, commits_money=commits_money, approval_id=approval_id)
        verdict = guard.check(text, amounts={a for a in amounts if a}, quantities={q for q in quantities if q},
                              now=now, sie=self.guard_model or self.sie, require_model=True)
        out = out.with_guard(verdict)
        if out.sendable:
            out = out.mark_sendable()
        submitted = self.outbox.submit(out)
        if self.store is not None:
            self.store.record_outbound_message(submitted, at=now)
        return submitted

    # ------------------------------------------------------------------ dossier
    def _message_evidence(self, msg, text, sku_decision: Decision | None, qty,
                          *, voice_prov: Provenance | None = None) -> list[EvidenceRef]:
        ev: list[EvidenceRef] = []
        doc = f"{msg.raw.doc_id}:text"
        src = voice_prov or (Provenance(source=Source.KAPSO) if msg.transcript_source else Provenance())
        top = sku_decision.top if sku_decision else None
        if top and top.window and top.window in text:
            prov = (self.sie.provenance("encode", score=round(top.dense, 4)) if not top.exact else src)
            ev.append(EvidenceRef.from_text(doc, text, top.window, provenance=prov))
        for q in find_quantities(text):
            if q.cases == qty:
                ev.append(EvidenceRef.from_text(doc, text, q.quote, provenance=src))
                break
        if not ev and text:
            ev.append(EvidenceRef(doc_id=doc, sha256=sha256_hex(text), quote=text[:200], provenance=src))
        return ev

    def _dossier(self, claim, dec: LineDecision, scheme, party_how, sku_decision, steps, answered,
                 *, lang: Language = Language.EN) -> dict:
        party = self.world.parties[claim.party_id]
        line = claim.lines[0]
        total = dec.amount
        level = approval_level(total, self.senior_at)
        match = None
        if sku_decision is not None:
            match = {"outcome": sku_decision.outcome.value, "reason": sku_decision.reason,
                     "candidates": [{"sku": c.owner, "exact_alias": c.exact, "phrase": c.window, "alias": c.alias,
                                     "bge_m3_cosine": round(c.dense, 4), "cosine_on_phrase": round(c.at_window, 4),
                                     "reranker_logit": None if c.rerank_logit is None else round(c.rerank_logit, 3),
                                     "ranks": c.ranks} for c in sku_decision.candidates[:3]]}
        sku_name = self.world.skus[line.sku_code].name
        return {
            "claim_id": claim.id, "version": claim.version, "status": claim.status.value,
            "approval_level": level.value if level is not ApprovalLevel.NONE else None,
            "party": {"id": party.id, "name": party.name, "matched_by": party_how},
            "scheme": {"id": scheme.id, "title": scheme.title},
            "sku": {"code": line.sku_code, "name": sku_name, "match": match},
            "clarification": {"question_for": answered[0], "answer": answered[1]} if answered else None,
            "quantity": {"claimed": line.claimed_qty.value if line.claimed_qty else None, "eligible": dec.eligible_qty, "excess": dec.excess_qty},
            "amount": str(dec.amount.amount), "held_amount": str(dec.held_amount.amount),
            "rules": [{"rule": r.rule_id, "outcome": r.outcome.value, "code": r.code,
                       "params": {k: _jsonable(v) for k, v in r.params.items()},
                       "evidence": [_ev_json(e) for e in r.evidence]} for r in dec.results],
            "evidence": [_ev_json(e) for e in line.evidence],
            "invoice_lines": [ln.key for ln in dec.used_lines],
            "explanations": build_explanations(dec, scheme, claim, lang=lang, sku_name=sku_name),
        }


def _decision_step(name: str, d: Decision) -> dict:
    return {"step": name, "outcome": d.outcome.value, "owner": d.owner, "reason": d.reason, "options": d.options,
            "top": [(c.owner, round(c.dense, 3), round(c.at_window, 3),
                     None if c.rerank_logit is None else round(c.rerank_logit, 2)) for c in d.candidates[:3]]}


def _ev_json(e: EvidenceRef) -> dict:
    out = {"doc": e.doc_id, "quote": e.quote, "page": e.page, "source": e.provenance.source.value}
    if e.provenance.model:
        out.update(model=e.provenance.model, served_by=e.provenance.served_by, score=e.provenance.score)
    return out


def _jsonable(v):
    if isinstance(v, Money):
        return str(v.amount)
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    if isinstance(v, (list, tuple, set, frozenset)):
        return [_jsonable(x) for x in v]
    return v


def _d(day: dt.date) -> str:
    return day.strftime("%d %b %Y")
