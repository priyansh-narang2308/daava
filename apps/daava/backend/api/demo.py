"""Deterministic demo fixture store and replay helpers (DAAVA-070).

Only mounted when `DAAVA_ENV=development`. Runs the exact same pipeline as
production webhooks using synthetic fixtures (never hardcodes output dossiers).
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Callable

from kit.mocks import fake_kapso_event, parse_webhook

from ..engine.pipeline import Daava
from ..models.message import InboundMessage

DEMO_NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)

DEMO_CASES: list[tuple[str, str, str, str]] = [
    (
        "1 Hinglish text",
        "919800000101",
        "text",
        "Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, "
        "winter scheme ka claim bana do.",
    ),
    (
        "2 Hindi voice (Kapso transcript)",
        "919800000102",
        "voice",
        "गुप्ता जी की दुकान से बोल रहे हैं। बड़े वाले क्रंची बाइट्स की पैंतीस पेटी का स्कीम क्लेम डाल दीजिए।",
    ),
    (
        "3 Hinglish, unclear",
        "919800000103",
        "text",
        "Verma ji ka crunchy bites wala claim daal do, 40 peti.",
    ),
    (
        "3 follow-up answer",
        "919800000103",
        "text",
        "200 wala",
    ),
    (
        "4 English + invoice PDF",
        "919800000104",
        "pdf",
        "Please file the Kurkuri winter scheme claim for 50 cases of Crunchy Bites 75g, invoice attached.",
    ),
    (
        "6 Photo of handwritten chit",
        "919800000103",
        "image",
        "Bhaiya, scheme claim ka parcha bhej raha hoon.",
    ),
]

DEMO_IMAGE = "chit_verma_crunchy.jpg"


class LocalFixtureMedia:
    """Fetches local synthetic invoices and audio clips for demo replays."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir

    def fetch(self, url: str) -> bytes:
        if not url or ".." in url or "\\" in url or "\x00" in url:
            raise ValueError(f"unsafe media path in URL: {url!r}")
        name = url.rsplit("/", 1)[-1]
        if not name or name in (".", ".."):
            raise ValueError(f"unsafe media filename in URL: {url!r}")
        for folder in ("invoices", "audio", "images"):
            base_dir = (self.data_dir / folder).resolve()
            candidate = (base_dir / name).resolve()
            if candidate.parent == base_dir and candidate.is_file():
                return candidate.read_bytes()
        raise FileNotFoundError(f"synthetic media not found for {url}")


def build_demo_event(seq: int, phone: str, kind: str, text: str,
                     *, media_filename: str = "NTL-26-27-1290.pdf") -> dict:
    """Create a Kapso-shaped webhook payload for a synthetic demo input."""
    msg_id = f"wamid.DEMO{seq:03d}"
    if kind == "image":
        msg = {
            "id": msg_id,
            "from": phone,
            "type": "image",
            "kapso": {
                "has_media": True,
                "content": text,
                "media_data": {"content_type": "image/jpeg", "filename": DEMO_IMAGE, "url": f"mock://media/{DEMO_IMAGE}"},
            },
        }
        return {
            "type": "whatsapp.message.received",
            "data": {"message": msg, "conversation": {"id": f"conv-{phone[-3:]}"}},
        }
    if kind == "pdf":
        msg = {
            "id": msg_id,
            "from": phone,
            "type": "document",
            "kapso": {
                "has_media": True,
                "content": text,
                "media_data": {
                    "content_type": "application/pdf",
                    "filename": media_filename,
                    "url": f"mock://media/{media_filename}",
                },
            },
        }
        return {
            "type": "whatsapp.message.received",
            "data": {"message": msg, "conversation": {"id": f"conv-{phone[-3:]}"}},
        }
    ev = fake_kapso_event(text, sender=phone, msg_id=msg_id, transcript=(kind == "voice"))
    ev["data"]["conversation"]["id"] = f"conv-{phone[-3:]}"
    return ev


def replay_demo_cases(daava: Daava, *, clock: Callable[[], dt.datetime] = lambda: DEMO_NOW) -> list[dict]:
    """Reset runtime state and replay all canonical synthetic demo cases (5 + the photo case) deterministically."""
    daava.reset()
    results: list[dict] = []
    for idx, (label, phone, kind, text) in enumerate(DEMO_CASES, 1):
        payload = build_demo_event(idx, phone, kind, text)
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        for event in parse_webhook(raw):
            msg = InboundMessage.from_kapso(event, received_at=clock(), idempotency_key=f"demo-{idx}")
            r = daava.handle(msg)
            results.append({
                "case": label,
                "message_id": msg.id,
                "status": r.status,
                "claim_id": r.claim.id if r.claim else None,
            })

    run = daava.run_distributor("R-05", "KF-CB-200", as_of=clock())
    results.append({
        "case": "5 ERP ledger run",
        "message_id": None,
        "status": run.status,
        "claim_id": run.claim.id if run.claim else None,
    })
    return results
