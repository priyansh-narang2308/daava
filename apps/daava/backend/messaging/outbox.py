"""Outbound sender with dry-run default (minimal DAAVA-061).

Dry run is the only mode built: messages that pass `OutboundMessage.mark_sendable()`
are recorded in the outbox (and optionally a JSONL file) instead of reaching
WhatsApp. A live Kapso sender needs (1) the send endpoint verified from Kapso's
docs, (2) DAAVA_LIVE_SEND=1, (3) a sandbox-number allow-list, and (4) explicit
user approval at the time. None of that is done, so live sending raises.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from ..models.message import OutboundMessage, OutboundStatus


class LiveSendDisabled(RuntimeError):
    pass


@dataclass
class DryRunOutbox:
    path: Path | None = None
    sent: list[OutboundMessage] = field(default_factory=list)
    held: list[OutboundMessage] = field(default_factory=list)

    def submit(self, msg: OutboundMessage) -> OutboundMessage:
        """Record a READY message as sent (dry run); anything else is held, never dropped."""
        if msg.status is not OutboundStatus.READY:
            self.held.append(msg)
            return msg
        done = OutboundMessage.model_validate({**msg.model_dump(), "status": OutboundStatus.SENT})
        self.sent.append(done)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"dry_run": True, **done.model_dump(mode="json")}, ensure_ascii=False) + "\n")
        return done


def live_send(msg: OutboundMessage, *, enabled: bool, allowlist: set[str], base_url: str, api_key: str,
              phone_number_id: str, post=None) -> dict:
    """Send ONE guard-passed message through Kapso (WhatsApp Cloud API proxy). Never called automatically:
    only from the human-triggered `POST /outbox/{id}/send-live`. Endpoint per
    https://docs.kapso.ai/docs/whatsapp/send-messages/text (verified 2026-12-03)."""
    phone = (msg.to.phone or "").lstrip("+")
    if not enabled:
        raise LiveSendDisabled("DAAVA_LIVE_SEND is not 1")
    if msg.status is not OutboundStatus.SENT or msg.guard is None or msg.guard.label.value != "SAFE":
        raise LiveSendDisabled("only guard-passed messages can be sent live")
    if phone not in allowlist:
        raise LiveSendDisabled("recipient is not on DAAVA_LIVE_SEND_ALLOWLIST")
    if not (api_key and phone_number_id):
        raise LiveSendDisabled("KAPSO_API_KEY / KAPSO_PHONE_NUMBER_ID not set")
    url = f"{base_url.rstrip('/')}/meta/whatsapp/v24.0/{phone_number_id}/messages"
    body = {"messaging_product": "whatsapp", "to": phone, "type": "text", "text": {"body": msg.text}}
    if post is None:
        import httpx
        post = httpx.post
    resp = post(url, json=body, headers={"X-API-Key": api_key}, timeout=20)
    data = resp.json() if resp.content else {}
    if resp.status_code >= 300:
        raise LiveSendFailed(f"Kapso returned {resp.status_code}: {str(data)[:300]}")
    return {"wamid": (data.get("messages") or [{}])[0].get("id"), "status_code": resp.status_code}


class LiveSendFailed(RuntimeError):
    pass
