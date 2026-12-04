"""HTTP surface: Kapso webhook receiver, console API, trace export, and dev demo controls.

POST /webhooks/kapso        - Kapso delivery (HMAC-SHA256 + idempotency dedupe).
GET  /                      - Single-file approval & trace console (DECISION-04).
GET  /meta                  - Runtime mode, entity catalogs, queue counts.
GET  /claims, /claims/{id}  - Claims list and dossiers with trace, audit history, outbox.
GET  /claims/{id}/trace     - PII-redacted trace JSON export (DAAVA-065).
GET  /activity              - Redacted inbound/pipeline activity feed.
POST /claims/{id}/approve   - Named human approval (money waits for this).
POST /claims/{id}/reject    - Named human rejection with explicit reason (DAAVA-068).
POST /runs/distributor      - Month-end ledger run for one retailer (DEMO case 5).
GET  /outbox                - Dry-run sent and guard-blocked outbound messages.
POST /demo/{reset,replay,message} - Repeatable demo controls (DAAVA_ENV=development only).
"""
from __future__ import annotations

import functools

from contextlib import asynccontextmanager
import datetime as dt
import json
import os
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator

from kit.mocks import Deduper, parse_webhook, verify_signature

from ..agent.planner import run_agent_claim
from ..config import get_settings
from ..engine.pipeline import Daava
from ..extraction.circular import extract_circular
from ..ingestion.image import InvalidImageError, MAX_IMAGE_BYTES, OcrUnavailableError, extract_image_text
from ..ingestion.ledger_csv import parse_ledger_csv
from ..ingestion.pdf import InvalidPdfError, MAX_PDF_BYTES, NoTextLayer, ingest_pdf
from ..ingestion.world import load_world
from ..messaging.media import CompositeMediaStore, KapsoMediaClient
from ..models.evidence import sha256_hex
from ..messaging.outbox import DryRunOutbox, LiveSendDisabled, LiveSendFailed, live_send
from ..models.claim import ClaimStatus
from ..models.schemas import SCHEMA_MODELS
from ..sie.client import FakeSIE, SIE
from ..store.db import DaavaStore
from .demo import DEMO_NOW, LocalFixtureMedia, build_demo_event, replay_demo_cases
from .webhooks import WebhookQueue, process_kapso_events

FRONTEND_HTML = Path(__file__).resolve().parents[2] / "frontend" / "src" / "index.html"
MAX_WEBHOOK_BYTES = 1 * 1024 * 1024  # 1 MiB webhook ceiling
MAX_CSV_BYTES = 5 * 1024 * 1024  # 5 MiB ledger CSV ceiling


def _strip_non_empty(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("value must not be blank or whitespace-only")
    return cleaned


class ApproveBody(BaseModel):
    approver_id: str = Field(min_length=1)
    approval_id: str = Field(min_length=1)

    @field_validator("approver_id", "approval_id")
    @classmethod
    def _non_blank(cls, v: str) -> str:
        return _strip_non_empty(v)


class RejectBody(BaseModel):
    approver_id: str = Field(min_length=1)
    reason: str = Field(min_length=1)

    @field_validator("approver_id", "reason")
    @classmethod
    def _non_blank(cls, v: str) -> str:
        return _strip_non_empty(v)


class RunBody(BaseModel):
    party_id: str = Field(min_length=1)
    sku: str = Field(min_length=1)

    @field_validator("party_id", "sku")
    @classmethod
    def _non_blank(cls, v: str) -> str:
        return _strip_non_empty(v)


class DemoMessageBody(BaseModel):
    sender_phone: str = Field(min_length=10, max_length=15)
    text: str = Field(min_length=1)
    format: str = "text"
    media_filename: str = "NTL-26-27-1290.pdf"

    @field_validator("sender_phone", "text")
    @classmethod
    def _non_blank(cls, v: str) -> str:
        return _strip_non_empty(v)

    @field_validator("media_filename")
    @classmethod
    def _safe_filename(cls, v: str) -> str:
        cleaned = _strip_non_empty(v)
        if cleaned in (".", "..") or any(sep in cleaned for sep in ("/", "\\", "..", "\x00")):
            raise ValueError("media_filename must be a bare filename without path traversal")
        return cleaned


class AgentPlanBody(BaseModel):
    text: str = Field(min_length=1)
    sender_phone: str = ""
    mode: str = "scripted"
    model: str = "qwen3.5:2b"
    received_on: str = "2026-12-02"

    @field_validator("text", "mode", "model", "received_on")
    @classmethod
    def _non_blank(cls, v: str) -> str:
        return _strip_non_empty(v)


def build_app(
    daava: Daava,
    webhook_secret: str,
    clock: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.timezone.utc),
    *,
    env_name: str | None = None,
    demo_enabled: bool | None = None,
    async_webhooks: bool = False,
    live_sender: Callable | None = None,
    live_log: Path | None = None,
) -> FastAPI:
    # Record of messages already delivered live; persisted so a restart can never cause a second send.
    live_sent: dict[str, dict] = json.loads(live_log.read_text()) if live_log and live_log.exists() else {}
    webhook_queue = WebhookQueue(daava, clock=clock)

    @asynccontextmanager
    async def _lifespan(_app: FastAPI):
        if async_webhooks:
            webhook_queue.ensure_started()
        try:
            yield
        finally:
            webhook_queue.shutdown(wait=True, timeout=3.0)

    app = FastAPI(title="Daava", version="0.1.0", lifespan=_lifespan)
    app.state.webhook_queue = webhook_queue

    @app.middleware("http")
    async def _security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response
    dedupe = Deduper()
    active_env = env_name if env_name is not None else os.environ.get("DAAVA_ENV", "development")
    allow_demo = (active_env == "development") if demo_enabled is None else demo_enabled
    demo_seq = 100

    def _require_demo() -> None:
        if not allow_demo:
            raise HTTPException(403, "demo controls are disabled unless DAAVA_ENV=development")

    @app.get("/", include_in_schema=False)
    def console_index():
        if not FRONTEND_HTML.is_file():
            raise HTTPException(404, "console HTML not found")
        return FileResponse(FRONTEND_HTML)

    @app.get("/meta")
    def meta():
        statuses = [c.status for c in daava.claims.values()]
        sie_backend = (
            "fake (offline)"
            if isinstance(daava.sie, FakeSIE)
            else f"local SIE ({getattr(daava.sie, 'base_url', 'http://127.0.0.1:8090')})"
        )
        audit_info = {"persisted": False, "verified": True, "count": 0}
        if daava.store is not None:
            v = daava.store.verify_audit_chain()
            audit_info = {"persisted": True, "verified": v.ok, "count": v.count}
        return {
            "env": active_env,
            "demo_controls_enabled": allow_demo,
            "live_send_enabled": live_sender is not None,
            "guard_model": getattr(getattr(daava, "guard_model", None), "model", None) or "fastino/gliguard-LLMGuardrails-300M",
            "ocr_engine": (f"sie-serverless:{daava.ocr.model}" if getattr(daava, "ocr", None) is not None
                           and hasattr(daava.ocr, "model") else "tesseract-local"),
            "async_webhooks": async_webhooks,
            "sie_backend": sie_backend,
            "audit": audit_info,
            "counts": {
                "claims": len(daava.claims),
                "pending_approval": sum(1 for s in statuses if s is ClaimStatus.PENDING_APPROVAL),
                "on_hold": sum(1 for s in statuses if s is ClaimStatus.ON_HOLD),
                "approved": sum(1 for s in statuses if s is ClaimStatus.APPROVED),
                "rejected": sum(1 for s in statuses if s is ClaimStatus.REJECTED),
                "outbox_sent": len(daava.outbox.sent),
                "outbox_held": len(daava.outbox.held),
                "clarifications_open": len(daava.pending),
            },
            "parties": [
                {
                    "id": p.id,
                    "name": p.name,
                    "city": p.city,
                    "masked_phone": f"…{p.phone[-4:]}" if p.phone else None,
                    "phone": p.phone if allow_demo else None,
                }
                for p in daava.world.parties.values()
            ],
            "skus": [
                {"code": s.code, "name": s.name, "pack_size": s.pack_size}
                for s in daava.world.skus.values()
            ],
            "schemes": [
                {
                    "id": s.id,
                    "title": s.title,
                    "valid_from": s.valid_from.isoformat(),
                    "valid_to": s.valid_to.isoformat(),
                }
                for s in daava.world.schemes.values()
            ],
        }

    @app.post("/webhooks/kapso")
    async def kapso_webhook(request: Request, mode: str | None = None):
        if not webhook_secret:
            raise HTTPException(503, "KAPSO_WEBHOOK_SECRET is not set; refusing unsigned traffic")
        if mode is not None and mode not in {"async", "sync"}:
            raise HTTPException(400, f"unsupported processing mode: {mode!r}")
        raw = await request.body()
        if len(raw) > MAX_WEBHOOK_BYTES:
            raise HTTPException(413, f"webhook payload exceeds {MAX_WEBHOOK_BYTES} byte limit")
        if not verify_signature(raw, request.headers.get("X-Webhook-Signature"), webhook_secret):
            raise HTTPException(401, "bad signature")
        key = request.headers.get("X-Idempotency-Key")
        first = daava.store.record_idempotency_key(key, now=clock()) if daava.store is not None else dedupe.first_time(key)
        if not first:
            return {"ok": True, "duplicate": True, "queued": False, "results": []}
        try:
            events = parse_webhook(raw)
        except (ValueError, UnicodeDecodeError) as exc:
            raise HTTPException(400, f"malformed webhook payload: {exc}") from exc
        use_async = async_webhooks if mode is None else (mode == "async")
        if use_async:
            job = webhook_queue.enqueue(events, received_at=clock(), idempotency_key=key)
            return JSONResponse(
                {"ok": True, "duplicate": False, "queued": True, "job_id": job["job_id"], "status": job["status"], "results": []},
                status_code=202,
            )
        out = process_kapso_events(daava, events, received_at=clock(), idempotency_key=key)
        return {"ok": True, "duplicate": False, "queued": False, "results": out}

    @app.get("/jobs")
    def jobs():
        return webhook_queue.list()

    @app.get("/jobs/{job_id}")
    def job_status(job_id: str):
        job = webhook_queue.get(job_id)
        if job is None:
            raise HTTPException(404, "no such webhook job")
        return job

    @app.get("/claims")
    def claims():
        rows = []
        for c in daava.claims.values():
            d = daava.dossiers.get(c.id, {})
            line = c.lines[0]
            rows.append({
                "id": c.id,
                "party_id": c.party_id,
                "party_name": d.get("party", {}).get("name", c.party_id),
                "scheme_id": c.scheme_id,
                "scheme_title": d.get("scheme", {}).get("title", c.scheme_id),
                "sku_code": line.sku_code,
                "sku_name": d.get("sku", {}).get("name", line.sku_code),
                "status": c.status.value,
                "total": str(c.total.amount),
                "held_amount": d.get("held_amount", "0"),
                "approval_level": d.get("approval_level"),
                "version": c.version,
                "received_on": c.received_on.isoformat(),
                "reason_codes": list(line.reason_codes),
                "approval": d.get("approval"),
                "rejection": d.get("rejection"),
            })
        return rows

    @app.get("/claims/{claim_id}")
    def claim(claim_id: str):
        if claim_id not in daava.dossiers:
            raise HTTPException(404, "no such claim")
        trace = daava.claim_trace(claim_id)
        return {
            **daava.dossiers[claim_id],
            "history": trace["history"],
            "trace": trace,
            "outbox": trace["outbox"],
        }

    @app.get("/claims/{claim_id}/trace")
    def claim_trace(claim_id: str, download: bool = False):
        if claim_id not in daava.claims:
            raise HTTPException(404, "no such claim")
        payload = daava.claim_trace(claim_id)
        headers = {"Content-Disposition": f'attachment; filename="trace-{claim_id}.json"'} if download else {}
        return JSONResponse(payload, headers=headers)

    @app.get("/activity")
    def activity():
        return list(reversed(daava.activity))

    @app.get("/audit")
    def audit():
        if daava.store is None:
            return {"persisted": False, "verified": True, "count": 0, "broken_seq": None, "events": []}
        v = daava.store.verify_audit_chain()
        return {
            "persisted": True,
            "verified": v.ok,
            "count": v.count,
            "broken_seq": v.broken_seq,
            "reason": v.reason,
            "events": daava.store.list_audit(),
        }

    @app.post("/claims/{claim_id}/approve")
    def approve(claim_id: str, body: ApproveBody):
        if claim_id not in daava.claims:
            raise HTTPException(404, "no such claim")
        try:
            r = daava.approve(claim_id, body.approver_id, body.approval_id, now=clock())
        except ValueError as e:
            raise HTTPException(409, str(e)) from e
        return {"status": r.status, "reply": r.reply.text if r.reply else None,
                "reply_status": r.reply.status.value if r.reply else None}

    @app.post("/claims/{claim_id}/reject")
    def reject(claim_id: str, body: RejectBody):
        if claim_id not in daava.claims:
            raise HTTPException(404, "no such claim")
        try:
            r = daava.reject(claim_id, body.approver_id, body.reason, now=clock())
        except ValueError as e:
            raise HTTPException(409, str(e)) from e
        return {"status": r.status, "reply": r.reply.text if r.reply else None,
                "reply_status": r.reply.status.value if r.reply else None}

    @app.post("/runs/distributor")
    def run(body: RunBody):
        if body.party_id not in daava.world.parties:
            raise HTTPException(404, f"unknown party {body.party_id}")
        if body.sku not in daava.world.skus:
            raise HTTPException(404, f"unknown sku {body.sku}")
        r = daava.run_distributor(body.party_id, body.sku, as_of=clock())
        return r.dossier

    def _outbox_view(msg) -> dict:
        data = msg.model_dump(mode="json")
        if not allow_demo and isinstance(data.get("to"), dict):
            data["to"]["phone"] = msg.to.masked
        return data

    @app.get("/outbox")
    def outbox():
        return {"sent_dry_run": [_outbox_view(m) for m in daava.outbox.sent],
                "held": [_outbox_view(m) for m in daava.outbox.held]}

    @app.post("/outbox/{out_id}/send-live")
    def send_live(out_id: str):
        """Human-triggered: send ONE guard-passed outbox message to WhatsApp via Kapso. Off unless configured."""
        if live_sender is None:
            raise HTTPException(403, "live sending is not configured (DAAVA_LIVE_SEND=1 and an allow-list are required)")
        msg = next((m for m in daava.outbox.sent if m.id == out_id), None)
        if msg is None:
            raise HTTPException(404, "no guard-passed outbox message with that id")
        if _delivered(msg):
            return {"out_id": out_id, "already_sent": True, **live_sent[out_id]}
        try:
            result = live_sender(msg)
        except LiveSendDisabled as exc:
            raise HTTPException(403, str(exc)) from exc
        except LiveSendFailed as exc:
            raise HTTPException(502, str(exc)) from exc
        live_sent[out_id] = {**result, "sent_at": clock().isoformat(), "text_sha256": sha256_hex(msg.text),
                             "to_sha256": sha256_hex(msg.to.phone or "")}
        if live_log is not None:
            live_log.parent.mkdir(parents=True, exist_ok=True)
            live_log.write_text(json.dumps(live_sent, indent=2))
        return {"out_id": out_id, "already_sent": False, **live_sent[out_id]}

    def _delivered(msg) -> bool:
        # Ids restart after a demo reset, so a record only counts for the exact same text and recipient.
        rec = live_sent.get(msg.id)
        return bool(rec) and rec.get("text_sha256") == sha256_hex(msg.text) \
            and rec.get("to_sha256") == sha256_hex(msg.to.phone or "")

    @app.get("/outbox/live")
    def outbox_live():
        return {m.id: live_sent[m.id] for m in daava.outbox.sent if _delivered(m)}

    @app.get("/schemas")
    def schemas():
        return {name: model.model_json_schema() for name, model in SCHEMA_MODELS.items()}

    @app.post("/circulars/extract")
    async def extract_circular_endpoint(request: Request, doc_id: str = ""):
        """Extract and verify a scheme circular PDF from raw bytes (DAAVA-040/044/046)."""
        raw = await request.body()
        if len(raw) > MAX_PDF_BYTES:
            raise HTTPException(413, f"PDF exceeds {MAX_PDF_BYTES} byte limit")
        try:
            doc = ingest_pdf(raw, allow_scanned=False)
        except NoTextLayer as exc:
            raise HTTPException(422, {"error": str(exc), "needs_ocr": True}) from exc
        except InvalidPdfError as exc:
            raise HTTPException(400, str(exc)) from exc
        effective_doc_id = (doc_id or "").strip() or f"circular-{doc.sha256[:12]}"
        result = extract_circular(doc, doc_id=effective_doc_id, sie=daava.sie)
        return result.to_dict()

    @app.post("/ledger/import")
    async def import_ledger_endpoint(request: Request, doc_id: str = ""):
        """Validate and parse an ERP ledger CSV upload with row-level error reporting (DAAVA-043)."""
        raw = await request.body()
        if len(raw) > MAX_CSV_BYTES:
            raise HTTPException(413, f"CSV exceeds {MAX_CSV_BYTES} byte limit")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(400, f"CSV must be valid UTF-8: {exc}") from exc
        parsed = parse_ledger_csv(text, doc_id=(doc_id or "").strip() or "ledger:upload.csv", strict=False)
        status_code = 422 if parsed.errors and not parsed.entries else 200
        return JSONResponse(
            {
                "ok": parsed.ok,
                "doc_id": parsed.doc_id,
                "imported_invoices": len(parsed.invoice_lines),
                "imported_entries": len(parsed.entries),
                "invoice_keys": [ln.key for ln in parsed.invoice_lines],
                "errors": [{"line": e.line, "reason": e.reason, "raw": e.raw} for e in parsed.errors],
            },
            status_code=status_code,
        )

    @app.post("/claims/ocr")
    async def ocr_image_endpoint(request: Request):
        """OCR an uploaded claim/invoice image: SIE OCR when configured, else local Tesseract (DAAVA-042)."""
        raw = await request.body()
        if len(raw) > MAX_IMAGE_BYTES:
            raise HTTPException(413, f"Image exceeds {MAX_IMAGE_BYTES} byte limit")
        try:
            res = daava._read_photo(raw, []) if getattr(daava, "ocr", None) else extract_image_text(raw)
        except InvalidImageError as exc:
            raise HTTPException(400, str(exc)) from exc
        except OcrUnavailableError as exc:
            raise HTTPException(503, str(exc)) from exc
        return {
            "ok": bool(res.text),
            "engine": res.engine,
            "image_format": res.image_format,
            "sha256": res.sha256,
            "text": res.text,
            "invoices": [{"invoice_no": inv, "quote": q} for inv, q in res.invoices],
            "quantities": list(res.quantities),
        }

    @app.post("/agent/plan")
    def agent_plan_endpoint(body: AgentPlanBody):
        """Run the tool-calling agent planner (scripted or local Ollama) with deterministic verifiers."""
        if body.mode not in {"scripted", "local"}:
            raise HTTPException(400, f"unsupported planner mode: {body.mode!r}")
        return run_agent_claim(
            daava,
            body.text,
            sender_phone=body.sender_phone,
            received_on=body.received_on,
            mode=body.mode,
            model=body.model,
            save_trace=False,
        )

    @app.post("/demo/reset")
    def demo_reset():
        nonlocal dedupe
        _require_demo()
        daava.reset()
        webhook_queue.reset()
        dedupe = Deduper()
        return {"ok": True, "claims": 0}

    @app.post("/demo/replay")
    def demo_replay():
        nonlocal dedupe
        _require_demo()
        webhook_queue.reset()
        dedupe = Deduper()
        results = replay_demo_cases(daava, clock=lambda: DEMO_NOW)
        return {"ok": True, "results": results, "claims": len(daava.claims)}

    @app.post("/demo/message")
    def demo_message(body: DemoMessageBody):
        nonlocal demo_seq
        _require_demo()
        if body.format not in {"text", "voice", "pdf"}:
            raise HTTPException(400, f"unsupported demo format: {body.format}")
        demo_seq += 1
        payload = build_demo_event(
            demo_seq,
            body.sender_phone,
            body.format,
            body.text,
            media_filename=body.media_filename,
        )
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        out = process_kapso_events(
            daava,
            parse_webhook(raw),
            received_at=clock(),
            idempotency_key=f"ui-demo-{demo_seq}",
        )
        return {"ok": True, "results": out}

    return app


def create_app() -> FastAPI:
    """Factory entrypoint for `uvicorn apps.daava.backend.api.app:create_app --factory`."""
    settings = get_settings()
    world = load_world(settings.data_dir)
    use_fake = os.environ.get("DAAVA_SIE_MODE", "").lower() == "fake"
    sie = FakeSIE() if use_fake else SIE(base_url=settings.sie_base_url, timeout_s=settings.sie_timeout_seconds)
    remote_media = KapsoMediaClient(api_key=settings.kapso_api_key) if settings.has_kapso_credentials else None
    local_media = LocalFixtureMedia(settings.data_dir) if settings.env == "development" else None
    media = CompositeMediaStore(local_store=local_media, remote_store=remote_media) if (local_media or remote_media) else None
    secret = settings.kapso_webhook_secret or ("demo-webhook-secret-not-real" if settings.env == "development" else "")
    store = DaavaStore.from_database_url(settings.database_url)
    # Opt-in SIE Serverless stages (paid): photo OCR and the guard model share one hard spend cap (<= $5).
    ocr = guard_model = None
    want_ocr = os.environ.get("DAAVA_OCR", "").lower() == "sie-serverless"
    want_guard = os.environ.get("DAAVA_GUARD", "").lower() == "sie-serverless"
    if (want_ocr or want_guard) and settings.sie_api_key:
        from ..sie.serverless_guard import ServerlessGuard
        from ..sie.serverless_ocr import DEFAULT_OCR_MODEL, ServerlessOCR
        from ..sie.spend import SpendMeter

        meter = SpendMeter(float(os.environ.get("DAAVA_SERVERLESS_BUDGET_USD", "0")))
        if want_ocr:
            ocr = ServerlessOCR(api_key=settings.sie_api_key, budget_usd=meter.budget_usd, meter=meter,
                                model=os.environ.get("DAAVA_OCR_MODEL", DEFAULT_OCR_MODEL))
        if want_guard:
            guard_model = ServerlessGuard(api_key=settings.sie_api_key, meter=meter)
    daava = Daava(world, sie, outbox=DryRunOutbox(), media=media, store=store, ocr=ocr, guard_model=guard_model)
    live_sender = None
    if os.environ.get("DAAVA_LIVE_SEND") == "1":
        allow = {p.strip().lstrip("+") for p in os.environ.get("DAAVA_LIVE_SEND_ALLOWLIST", "").split(",") if p.strip()}
        live_sender = functools.partial(live_send, enabled=True, allowlist=allow, base_url=settings.kapso_base_url,
                                        api_key=settings.kapso_api_key, phone_number_id=settings.kapso_phone_number_id)
    return build_app(daava, secret, env_name=settings.env, async_webhooks=True, live_sender=live_sender,
                     live_log=Path(settings.data_dir) / "runtime" / "live_sent.json")
