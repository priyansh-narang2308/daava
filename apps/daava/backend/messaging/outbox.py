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


def live_send(_msg: OutboundMessage) -> None:
    raise LiveSendDisabled("live Kapso sending is not enabled (endpoint unverified; needs explicit approval)")
