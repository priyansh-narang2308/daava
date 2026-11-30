"""HTTP surface: Kapso webhook receiver (DAAVA-060) plus minimal console endpoints (slim DAAVA-064).

POST /webhooks/kapso  - Kapso delivery. Raw body HMAC-SHA256 in X-Webhook-Signature (hex),
                        dedupe on X-Idempotency-Key, single or {"batch": true, "data": [...]}.
                        Refused outright when KAPSO_WEBHOOK_SECRET is empty.
GET  /claims, /claims/{id}       - claims and their dossiers
POST /claims/{id}/approve        - a named person approves (money waits for this)
POST /runs/distributor           - month-end ledger run for one retailer (DEMO case 5)
GET  /outbox                     - what would have been sent (dry run)

Processing is synchronous here so the demo is deterministic; Kapso retries
immediately, +10 s and +40 s on non-2xx, so a slow model call must move to a
background queue before connecting a real number (noted in DAAVA-060).
"""
from __future__ import annotations

import datetime as dt
from typing import Callable

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from kit.mocks import Deduper, parse_webhook, verify_signature

from ..engine.pipeline import Daava
from ..models.message import InboundMessage, UnsupportedMessage


class ApproveBody(BaseModel):
    approver_id: str
    approval_id: str


class RunBody(BaseModel):
    party_id: str
    sku: str


def build_app(daava: Daava, webhook_secret: str,
              clock: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.timezone.utc)) -> FastAPI:
    app = FastAPI(title="Daava", version="0.1.0")
    dedupe = Deduper()

    @app.post("/webhooks/kapso")
    async def kapso_webhook(request: Request):
        if not webhook_secret:
            raise HTTPException(503, "KAPSO_WEBHOOK_SECRET is not set; refusing unsigned traffic")
        raw = await request.body()
        if not verify_signature(raw, request.headers.get("X-Webhook-Signature"), webhook_secret):
            raise HTTPException(401, "bad signature")
        key = request.headers.get("X-Idempotency-Key")
        if not dedupe.first_time(key):
            return {"ok": True, "duplicate": True, "results": []}
        out = []
        for event in parse_webhook(raw):
            try:
                msg = InboundMessage.from_kapso(event, received_at=clock(), idempotency_key=key)
            except UnsupportedMessage as e:
                out.append({"status": "UNSUPPORTED", "detail": str(e)})
                continue
            r = daava.handle(msg)
            out.append({"message_id": msg.id, "status": r.status, "claim_id": r.claim.id if r.claim else None,
                        "reply": r.reply.text if r.reply else None,
                        "reply_status": r.reply.status.value if r.reply else None})
        return {"ok": True, "duplicate": False, "results": out}

    @app.get("/claims")
    def claims():
        return [{"id": c.id, "party_id": c.party_id, "status": c.status.value, "total": str(c.total.amount)}
                for c in daava.claims.values()]

    @app.get("/claims/{claim_id}")
    def claim(claim_id: str):
        if claim_id not in daava.dossiers:
            raise HTTPException(404, "no such claim")
        return daava.dossiers[claim_id]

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

    @app.post("/runs/distributor")
    def run(body: RunBody):
        r = daava.run_distributor(body.party_id, body.sku, as_of=clock())
        return r.dossier

    @app.get("/outbox")
    def outbox():
        return {"sent_dry_run": [m.model_dump(mode="json") for m in daava.outbox.sent],
                "held": [m.model_dump(mode="json") for m in daava.outbox.held]}

    return app
