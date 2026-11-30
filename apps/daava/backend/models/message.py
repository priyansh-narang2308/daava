"""Inbound and outbound message models (DAAVA-013).

One shape for everything that comes in (WhatsApp via Kapso, web upload) and
everything that goes out. Kapso-specific facts (docs.kapso.ai, read
2026-11-17; see CLAUDE.md "Kapso"):
* a voice note arrives with Kapso's own transcript in `message.kapso.transcript`;
* media URLs in `kapso.media_data.url` are valid for 5 minutes;
* `origin == "history_sync"` marks old messages replayed on connect, which must
  not start new claims;
* retried deliveries share an `X-Idempotency-Key`.

Outbound messages are fail-closed: nothing is sendable without a SAFE guard
verdict for the exact text, and anything that commits money (an approved
credit, a payout confirmation) also needs an approval id. An acknowledgement
that states a computed amount "sent for approval" does not commit money.
"""
from __future__ import annotations

import datetime as dt
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from kit.india import script_of

from .evidence import sha256_hex

KAPSO_MEDIA_URL_TTL = dt.timedelta(minutes=5)


class Channel(str, Enum):
    WHATSAPP = "whatsapp"      # via Kapso
    WEB_UPLOAD = "web_upload"  # distributor uploads a circular / ledger in the console


class MessageFormat(str, Enum):
    TEXT = "text"
    VOICE = "voice"
    PDF = "pdf"
    IMAGE = "image"
    CSV = "csv"


class Language(str, Enum):
    EN = "en"
    HI_LATN = "hi-Latn"   # Hinglish in Latin script
    HI_DEVA = "hi-Deva"   # Hindi in Devanagari


class TranscriptSource(str, Enum):
    KAPSO = "kapso"             # Kapso's transcript, delivered with the webhook
    SIE_WHISPER = "sie_whisper"  # local SIE whisper-large-v3-turbo (blocked: APPROVAL-D)


class UnsupportedMessage(ValueError):
    """The inbound payload is a type Daava does not handle (sticker, location, ...)."""


def _aware(t: dt.datetime) -> dt.datetime:
    if t.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return t


class Sender(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    phone: str | None = None      # digits with country code, as Kapso sends `from`
    party_id: str | None = None   # filled once matched to a Party (DAAVA-048)
    display_name: str | None = None

    @field_validator("phone")
    @classmethod
    def _digits(cls, v: str | None) -> str | None:
        if v is None:
            return None
        d = "".join(c for c in v if c.isdigit())
        if not 10 <= len(d) <= 15:
            raise ValueError("phone must have 10-15 digits")
        return d

    @property
    def masked(self) -> str:
        """For logs and traces: keeps the last 4 digits only."""
        return f"…{self.phone[-4:]}" if self.phone else (self.party_id or "unknown")


class RawRef(BaseModel):
    """Where the original bytes are. sha256 is known for text at once and for media after download."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    doc_id: str = Field(min_length=1)
    sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    content_type: str | None = None
    filename: str | None = None
    media_url: str | None = None
    media_url_expires_at: dt.datetime | None = None


class KapsoMeta(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    message_id: str = Field(min_length=1)
    conversation_id: str | None = None
    phone_number_id: str | None = None
    idempotency_key: str | None = None
    is_history: bool = False


class InboundMessage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    channel: Channel
    format: MessageFormat
    received_at: dt.datetime
    sender: Sender
    raw: RawRef
    text: str | None = None                # message text or transcript; None for files until ingested
    caption: str | None = None             # text sent with a document or image
    transcript_source: TranscriptSource | None = None
    script: str | None = None              # kit.india.script_of: latin / devanagari / mixed
    language: Language | None = None       # set by the normaliser (DAAVA-039), not guessed here
    kapso: KapsoMeta | None = None

    @field_validator("received_at")
    @classmethod
    def _received_aware(cls, v: dt.datetime) -> dt.datetime:
        return _aware(v)

    @model_validator(mode="after")
    def _check(self) -> InboundMessage:
        if self.channel is Channel.WHATSAPP and self.kapso is None:
            raise ValueError("WhatsApp messages carry Kapso metadata")
        if self.format is MessageFormat.VOICE and self.text is not None and self.transcript_source is None:
            raise ValueError("a voice transcript must say where it came from")
        if self.format is MessageFormat.TEXT and not self.text:
            raise ValueError("a text message needs text")
        return self

    @property
    def should_process(self) -> bool:
        """History-sync replays are stored for context but never start a claim."""
        return not (self.kapso and self.kapso.is_history)

    def media_expired(self, now: dt.datetime) -> bool:
        exp = self.raw.media_url_expires_at
        return exp is not None and _aware(now) >= exp

    @classmethod
    def from_kapso(cls, event: dict[str, Any], *, received_at: dt.datetime,
                   idempotency_key: str | None = None) -> InboundMessage:
        """Build from one item of `kit.mocks.parse_webhook(raw_body)`.

        That helper already unwraps single and batched envelopes; this maps the
        WhatsApp message type to a Daava format and keeps Kapso's transcript.
        """
        _aware(received_at)
        raw_item = event.get("raw") or {}
        msg = raw_item.get("message") or {}
        k = msg.get("kapso") or {}
        media = k.get("media_data") if isinstance(k.get("media_data"), dict) else {}
        wa_type = (event.get("type") or msg.get("type") or "").lower()
        content_type = (media.get("content_type") or "").lower() or None
        filename = media.get("filename")
        fmt = _format_for(wa_type, content_type, filename)

        msg_id = event.get("message_id") or msg.get("id")
        if not msg_id:
            raise UnsupportedMessage("Kapso event has no message id")
        text = event.get("text") or None
        transcript_source = TranscriptSource.KAPSO if (fmt is MessageFormat.VOICE and event.get("is_transcript")) else None
        if fmt is MessageFormat.VOICE and transcript_source is None:
            text = None  # no transcript yet; DAAVA-041 transcribes the audio
        caption = None
        if fmt in (MessageFormat.PDF, MessageFormat.IMAGE, MessageFormat.CSV):
            caption, text = text, None  # the caption is not the document; ingestion reads the file

        url = media.get("url") or (k.get("media_url") if isinstance(k.get("media_url"), str) else None)
        raw = RawRef(
            doc_id=f"kapso:{msg_id}",
            sha256=sha256_hex(text) if fmt is MessageFormat.TEXT else None,
            content_type=content_type, filename=filename, media_url=url,
            media_url_expires_at=received_at + KAPSO_MEDIA_URL_TTL if url else None,
        )
        return cls(
            id=f"wa:{msg_id}", channel=Channel.WHATSAPP, format=fmt, received_at=received_at,
            sender=Sender(phone=event.get("from") or msg.get("from")), raw=raw, text=text, caption=caption,
            transcript_source=transcript_source, script=script_of(text or caption) if (text or caption) else None,
            kapso=KapsoMeta(message_id=msg_id, conversation_id=event.get("conversation_id"),
                            phone_number_id=(raw_item.get("phone_number_id") or None),
                            idempotency_key=idempotency_key, is_history=bool(event.get("history"))),
        )


def _format_for(wa_type: str, content_type: str | None, filename: str | None) -> MessageFormat:
    name = (filename or "").lower()
    if wa_type == "text":
        return MessageFormat.TEXT
    if wa_type in ("audio", "voice"):
        return MessageFormat.VOICE
    if wa_type == "image":
        return MessageFormat.IMAGE
    if wa_type == "document":
        if content_type == "application/pdf" or name.endswith(".pdf"):
            return MessageFormat.PDF
        if content_type in ("text/csv", "application/csv") or name.endswith(".csv"):
            return MessageFormat.CSV
        if (content_type or "").startswith("image/"):
            return MessageFormat.IMAGE
    raise UnsupportedMessage(f"unsupported WhatsApp message: type={wa_type!r} content_type={content_type!r}")


# ---------------------------------------------------------------------- outbound
class GuardLabel(str, Enum):
    SAFE = "SAFE"
    UNSAFE = "UNSAFE"
    ERROR = "ERROR"   # guard unavailable or failed -> treated as not safe (fail-closed)


class GuardVerdict(BaseModel):
    """Result of the outbound guard (DAAVA-036/037; SIE guard model or local fallback)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    label: GuardLabel
    checked_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    model: str = Field(min_length=1)           # e.g. the SIE guard model id, or "deterministic-v1"
    served_by: str | None = None              # SIE request.served_by, e.g. "local"
    categories: tuple[str, ...] = ()
    checked_at: dt.datetime

    @field_validator("checked_at")
    @classmethod
    def _checked_aware(cls, v: dt.datetime) -> dt.datetime:
        return _aware(v)


class OutboundStatus(str, Enum):
    DRAFT = "DRAFT"
    READY = "READY"     # guard SAFE for this exact text (+ approval when money is mentioned)
    SENT = "SENT"
    BLOCKED = "BLOCKED"


class NotSendable(ValueError):
    pass


class OutboundMessage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    channel: Channel = Channel.WHATSAPP
    to: Sender
    language: Language
    text: str = Field(min_length=1)
    payload: dict[str, Any] = Field(default_factory=dict)   # structured content (dossier ids, amounts as strings)
    in_reply_to: str | None = None
    claim_id: str | None = None
    commits_money: bool = False
    approval_id: str | None = None
    guard: GuardVerdict | None = None
    status: OutboundStatus = OutboundStatus.DRAFT

    @model_validator(mode="after")
    def _check(self) -> OutboundMessage:
        if self.status in (OutboundStatus.READY, OutboundStatus.SENT):
            problem = self.unsendable_reason()
            if problem:
                raise ValueError(f"cannot be {self.status.value}: {problem}")
        return self

    def unsendable_reason(self) -> str | None:
        if self.guard is None:
            return "no guard verdict"
        if self.guard.label is not GuardLabel.SAFE:
            return f"guard verdict is {self.guard.label.value}"
        if self.guard.checked_sha256 != sha256_hex(self.text):
            return "text changed after the guard checked it"
        if self.commits_money and not self.approval_id:
            return "commits money without an approval id"
        return None

    @property
    def sendable(self) -> bool:
        return self.unsendable_reason() is None

    def with_guard(self, verdict: GuardVerdict) -> OutboundMessage:
        """Attach a guard verdict; a non-SAFE verdict blocks the message."""
        status = OutboundStatus.BLOCKED if verdict.label is not GuardLabel.SAFE else OutboundStatus.DRAFT
        return self.model_copy(update={"guard": verdict, "status": status})

    def mark_sendable(self) -> OutboundMessage:
        problem = self.unsendable_reason()
        if problem:
            raise NotSendable(problem)
        return OutboundMessage.model_validate({**self.model_dump(), "status": OutboundStatus.READY})
