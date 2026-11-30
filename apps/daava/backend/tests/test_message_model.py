"""DAAVA-013: inbound/outbound message models, fed with Kapso-shaped webhook bodies.

Payloads come from kit.mocks (shapes copied from docs.kapso.ai). Fictional
numbers and text only; nothing is sent anywhere.
"""
import datetime as dt
import json

import pytest
from pydantic import ValidationError

from kit.mocks import fake_kapso_event, parse_webhook

from apps.daava.backend.models.evidence import sha256_hex
from apps.daava.backend.models.message import (Channel, GuardLabel, GuardVerdict, InboundMessage, Language,
                                               MessageFormat, NotSendable, OutboundMessage, OutboundStatus,
                                               Sender, TranscriptSource, UnsupportedMessage)

T0 = dt.datetime(2026, 12, 2, 10, 0, tzinfo=dt.timezone.utc)
CASE1 = ("Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, "
         "winter scheme ka claim bana do.")
CASE2 = "नवंबर में क्रंची बाइट्स बड़ा पैक पैंतीस पेटी लिया था"


def kapso(body: dict, **kw) -> InboundMessage:
    (event,) = parse_webhook(json.dumps(body).encode())
    return InboundMessage.from_kapso(event, received_at=T0, **kw)


def media_event(wa_type, content_type, filename, msg_id="wamid.FAKE9"):
    msg = {"id": msg_id, "from": "919800000002", "type": wa_type,
           "kapso": {"has_media": True, "content": "invoice attached", "media_data": {"content_type": content_type, "filename": filename,
                                                        "url": "https://example.invalid/media/1"}}}
    return {"type": "whatsapp.message.received", "data": {"message": msg, "conversation": {"id": "conv-FAKE"}}}


def test_case1_hinglish_text():
    m = kapso(fake_kapso_event(CASE1, msg_id="wamid.FAKE1"), idempotency_key="idem-1")
    assert (m.channel, m.format, m.text) == (Channel.WHATSAPP, MessageFormat.TEXT, CASE1)
    assert m.script == "latin" and m.language is None  # language is the normaliser's job
    assert m.raw.sha256 == sha256_hex(CASE1) and m.raw.doc_id == "kapso:wamid.FAKE1"
    assert m.kapso.idempotency_key == "idem-1" and m.kapso.conversation_id == "conv-FAKE"
    assert m.sender.phone == "919800000001" and m.sender.masked == "…0001" and m.should_process


def test_case2_voice_uses_kapso_transcript():
    m = kapso(fake_kapso_event(CASE2, transcript=True))
    assert m.format is MessageFormat.VOICE and m.transcript_source is TranscriptSource.KAPSO
    assert m.text == CASE2 and m.script == "devanagari"


def test_voice_without_transcript_waits_for_transcription():
    body = {"data": {"message": {"id": "wamid.FAKE3", "from": "919800000001", "type": "audio",
                                 "kapso": {"media_data": {"content_type": "audio/ogg", "filename": "v.ogg",
                                                          "url": "https://example.invalid/a"}}}}}
    m = kapso(body)
    assert m.format is MessageFormat.VOICE and m.text is None and m.transcript_source is None


@pytest.mark.parametrize("wa_type,ctype,name,fmt", [
    ("document", "application/pdf", "invoice.pdf", MessageFormat.PDF),
    ("document", "text/csv", "ledger.csv", MessageFormat.CSV),
    ("document", None, "ledger.CSV", MessageFormat.CSV),
    ("image", "image/jpeg", "bill.jpg", MessageFormat.IMAGE),
])
def test_media_formats_and_five_minute_url(wa_type, ctype, name, fmt):
    m = kapso(media_event(wa_type, ctype, name))
    assert m.format is fmt and m.text is None and m.raw.sha256 is None  # hashed after download (DAAVA-062)
    assert m.caption == "invoice attached"
    assert m.raw.media_url_expires_at == T0 + dt.timedelta(minutes=5)
    assert not m.media_expired(T0 + dt.timedelta(minutes=4, seconds=59))
    assert m.media_expired(T0 + dt.timedelta(minutes=5))


@pytest.mark.parametrize("wa_type,ctype", [("sticker", "image/webp"), ("location", None), ("document", "application/zip")])
def test_unsupported_types_rejected(wa_type, ctype):
    with pytest.raises(UnsupportedMessage):
        kapso(media_event(wa_type, ctype, "x.bin"))


def test_history_sync_is_not_processed():
    body = fake_kapso_event("purana message")
    body["data"]["message"]["kapso"] = {"origin": "history_sync"}
    assert not kapso(body).should_process


def test_batched_envelope():
    body = {"batch": True, "data": [fake_kapso_event("a", msg_id="wamid.A")["data"],
                                    fake_kapso_event("b", msg_id="wamid.B")["data"]]}
    msgs = [InboundMessage.from_kapso(e, received_at=T0) for e in parse_webhook(json.dumps(body).encode())]
    assert [m.kapso.message_id for m in msgs] == ["wamid.A", "wamid.B"]


def test_inbound_validation():
    with pytest.raises(ValidationError, match="timezone-aware"):
        InboundMessage(id="m", channel="web_upload", format="csv", received_at=dt.datetime(2026, 12, 2),
                       sender=Sender(), raw={"doc_id": "d"})
    with pytest.raises(ValidationError, match="Kapso metadata"):
        InboundMessage(id="m", channel="whatsapp", format="text", received_at=T0, sender=Sender(),
                       raw={"doc_id": "d"}, text="hi")
    with pytest.raises(ValidationError, match="where it came from"):
        InboundMessage(id="m", channel="web_upload", format="voice", received_at=T0, sender=Sender(),
                       raw={"doc_id": "d"}, text="hi")


# ---------------------------------------------------------------- outbound
REPLY = "Aapka claim ₹1,200.00 ka approval ke liye bheja gaya hai."


def verdict(text=REPLY, label=GuardLabel.SAFE):
    return GuardVerdict(label=label, checked_sha256=sha256_hex(text), model="deterministic-v1",
                        served_by="local", checked_at=T0)


def reply(**kw):
    base = dict(id="out-1", to=Sender(phone="919800000001"), language=Language.HI_LATN, text=REPLY,
                commits_money=True, approval_id="APR-1", claim_id="C-0001")
    return OutboundMessage(**{**base, **kw})


def test_outbound_without_guard_cannot_be_sendable():
    out = reply()
    assert not out.sendable
    with pytest.raises(NotSendable, match="no guard verdict"):
        out.mark_sendable()
    with pytest.raises(ValidationError, match="no guard verdict"):
        reply(status=OutboundStatus.READY)


def test_safe_guard_makes_it_sendable():
    out = reply().with_guard(verdict()).mark_sendable()
    assert out.status is OutboundStatus.READY and out.sendable


@pytest.mark.parametrize("label", [GuardLabel.UNSAFE, GuardLabel.ERROR])
def test_unsafe_or_failed_guard_blocks(label):
    out = reply().with_guard(verdict(label=label))
    assert out.status is OutboundStatus.BLOCKED
    with pytest.raises(NotSendable, match=label.value):
        out.mark_sendable()


def test_text_changed_after_guard_is_not_sendable():
    out = reply().with_guard(verdict()).model_copy(update={"text": REPLY.replace("1,200", "12,000")})
    with pytest.raises(NotSendable, match="text changed"):
        out.mark_sendable()


def test_money_needs_approval_id():
    with pytest.raises(NotSendable, match="approval"):
        reply(approval_id=None).with_guard(verdict()).mark_sendable()
    ok = reply(approval_id=None, commits_money=False).with_guard(verdict()).mark_sendable()
    assert ok.status is OutboundStatus.READY
