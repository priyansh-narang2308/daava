"""Trace and audit export helpers with automatic PII redaction (DAAVA-065).

Redacts Indian phone numbers, GSTINs, PANs, Aadhaar numbers, UPI handles, emails,
IFSC codes, and tokens via `kit.india.redact` before exporting trace logs. Records
SIE model calls, latencies, `served_by`, and `credits: 0` on local runs.
"""
from __future__ import annotations

import re
from typing import Any

from kit.india import redact

from ..models.claim import Claim
from ..models.message import OutboundMessage

_EXTRA_SENSITIVE_PATTERNS = (
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b"), "[API_KEY]"),
    (re.compile(r"\b91[6-9]\d{9}\b"), "[PHONE]"),
    (re.compile(r"(?<!\d)[2-9]\d{3}[\s-]\d{4}[\s-]\d{4}(?!\d)"), "[AADHAAR]"),
)


def redact_value(val: Any) -> Any:
    """Recursively redact PII spans inside JSON-serializable trace values."""
    if isinstance(val, str):
        cleaned, _ = redact(val)
        for rx, tag in _EXTRA_SENSITIVE_PATTERNS:
            cleaned = rx.sub(tag, cleaned)
        return cleaned
    if isinstance(val, list):
        return [redact_value(x) for x in val]
    if isinstance(val, tuple):
        return [redact_value(x) for x in val]
    if isinstance(val, dict):
        return {k: redact_value(v) for k, v in val.items()}
    return val


def serialize_history(claim: Claim) -> list[dict[str, Any]]:
    """Convert claim state transitions into an audit timeline."""
    return [
        {
            "from_status": tr.from_status.value,
            "to_status": tr.to_status.value,
            "actor_kind": tr.actor.kind.value,
            "actor_id": tr.actor.id,
            "reason": redact_value(tr.reason),
            "at": tr.at.isoformat(),
            "approval_id": tr.approval_id,
            "dossier_version": tr.dossier_version,
        }
        for tr in claim.history
    ]


def serialize_outbox_for_claim(
    claim_id: str,
    sent: list[OutboundMessage],
    held: list[OutboundMessage],
) -> list[dict[str, Any]]:
    """Collect outbound messages (dry-run sent or blocked/held) tied to a claim."""
    rows: list[dict[str, Any]] = []
    for bucket, items in (("sent_dry_run", sent), ("held", held)):
        for msg in items:
            if msg.claim_id != claim_id:
                continue
            rows.append(
                {
                    "bucket": bucket,
                    "id": msg.id,
                    "to": redact_value(msg.to.masked),
                    "language": msg.language.value,
                    "text": redact_value(msg.text),
                    "status": msg.status.value,
                    "commits_money": msg.commits_money,
                    "approval_id": msg.approval_id,
                    "guard": msg.guard.model_dump(mode="json") if msg.guard else None,
                }
            )
    return rows


def build_claim_trace(
    claim: Claim,
    steps: list[dict[str, Any]],
    sent: list[OutboundMessage],
    held: list[OutboundMessage],
) -> dict[str, Any]:
    """Build a PII-redacted, JSON-serializable execution trace and audit record for a claim."""
    redacted_steps = redact_value(steps)
    sie_calls: list[dict[str, Any]] = []
    for step in redacted_steps:
        if isinstance(step, dict) and step.get("step") == "sie_calls":
            for call in step.get("calls", []):
                entry = dict(call)
                entry.setdefault("credits", 0)
                sie_calls.append(entry)

    total_ms = round(sum(float(c.get("ms") or 0.0) for c in sie_calls), 2)
    credits_debited = round(sum(float(c.get("credits") or 0.0)
                            for c in sie_calls), 6)
    return {
        "claim_id": claim.id,
        "version": claim.version,
        "status": claim.status.value,
        "total_sie_ms": total_ms,
        "credits_debited": credits_debited,
        "sie_calls": sie_calls,
        "steps": redacted_steps,
        "history": serialize_history(claim),
        "outbox": serialize_outbox_for_claim(claim.id, sent, held),
    }
