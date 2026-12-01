"""DAAVA-041: Voice note ingestion tests (offline FakeSIE + pipeline integration)."""
from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

import pytest

from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.voice import MAX_AUDIO_BYTES, UnsupportedAudioError, audio_format_for, resolve_voice
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.messaging.outbox import DryRunOutbox
from apps.daava.backend.models.evidence import Source
from apps.daava.backend.models.message import (Channel, InboundMessage, KapsoMeta, MessageFormat, RawRef, Sender,
                                               TranscriptSource)
from apps.daava.backend.sie.client import FakeSIE, SIEError

DATA = Path(__file__).resolve().parents[2] / "data"
T0 = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)
CASE2_HI = "गुप्ता जी की दुकान से बोल रहे हैं। बड़े वाले क्रंची बाइट्स की पैंतीस पेटी का स्कीम क्लेम डाल दीजिए।"


class StubAudioStore:
    def __init__(self, files: dict[str, bytes]):
        self.files = files

    def fetch(self, url: str) -> bytes:
        if url not in self.files:
            raise OSError(f"missing {url}")
        return self.files[url]


def voice_msg(*, url: str | None = "mock://audio/v.ogg", content_type: str | None = "audio/ogg; codecs=opus",
              filename: str | None = "v.ogg", kapso_text: str | None = None,
              expires_at: dt.datetime | None = None) -> InboundMessage:
    return InboundMessage(
        id="wa:wamid.V1",
        channel=Channel.WHATSAPP,
        format=MessageFormat.VOICE,
        received_at=T0,
        sender=Sender(phone="919800000102"),
        raw=RawRef(
            doc_id="kapso:wamid.V1",
            content_type=content_type,
            filename=filename,
            media_url=url,
            media_url_expires_at=expires_at or (T0 + dt.timedelta(minutes=5) if url else None),
        ),
        text=kapso_text,
        transcript_source=TranscriptSource.KAPSO if kapso_text else None,
        kapso=KapsoMeta(message_id="wamid.V1", conversation_id="conv-102"),
    )


@pytest.mark.parametrize("ctype,fname,expected", [
    ("audio/ogg; codecs=opus", None, "ogg"),
    ("audio/opus", "voice.opus", "opus"),
    ("audio/wav", None, "wav"),
    (None, "call.m4a", "m4a"),
    ("application/octet-stream", "note.mp3", "mp3"),
])
def test_audio_format_detection(ctype, fname, expected):
    assert audio_format_for(ctype, fname) == expected


def test_unsupported_audio_format_rejected():
    with pytest.raises(UnsupportedAudioError):
        audio_format_for("application/pdf", "circular.pdf")


def test_resolve_voice_prefers_sie_whisper_and_hashes_bytes():
    audio = b"OggS-fake-opus-payload"
    digest = hashlib.sha256(audio).hexdigest()
    sie = FakeSIE(transcripts={digest: CASE2_HI})
    msg = voice_msg(kapso_text="fallback text")
    res = resolve_voice(msg, sie, StubAudioStore({"mock://audio/v.ogg": audio}))
    assert res.text == CASE2_HI
    assert res.source is TranscriptSource.SIE_WHISPER
    assert res.sha256 == digest
    assert res.provenance is not None and res.provenance.source is Source.SIE_MODEL
    assert "whisper" in (res.provenance.model or "")
    assert res.segments and res.segments[0]["text"] == CASE2_HI


def test_resolve_voice_falls_back_to_kapso_on_sie_error_or_expiry():
    audio = b"OggS-fake-opus-payload"

    class BrokenSIE(FakeSIE):
        def transcribe(self, *a, **k):
            raise SIEError("whisper down")

    msg = voice_msg(kapso_text=CASE2_HI)
    res = resolve_voice(msg, BrokenSIE(), StubAudioStore({"mock://audio/v.ogg": audio}))
    assert res.text == CASE2_HI
    assert res.source is TranscriptSource.KAPSO
    assert res.provenance is not None and res.provenance.source is Source.KAPSO
    assert "SIEError" in (res.error or "")

    expired = voice_msg(kapso_text=CASE2_HI, expires_at=T0 - dt.timedelta(seconds=1))
    res_exp = resolve_voice(expired, FakeSIE(), StubAudioStore({"mock://audio/v.ogg": audio}))
    assert res_exp.text == CASE2_HI and res_exp.source is TranscriptSource.KAPSO


def test_resolve_voice_never_invents_text_when_untranscribable():
    msg = voice_msg(url=None, kapso_text=None)
    res = resolve_voice(msg, FakeSIE(), None)
    assert res.text is None and res.source is None

    oversized = b"x" * (MAX_AUDIO_BYTES + 1)
    msg_big = voice_msg(kapso_text=None)
    res_big = resolve_voice(msg_big, FakeSIE(), StubAudioStore({"mock://audio/v.ogg": oversized}))
    assert res_big.text is None and "exceeds" in (res_big.error or "")


def test_pipeline_transcribes_audio_without_kapso_transcript():
    audio = b"OggS-case2-audio"
    digest = hashlib.sha256(audio).hexdigest()
    # Exact alias in Devanagari so FakeSIE (offline) resolves it deterministically
    spoken = "गुप्ता जी की दुकान से बोल रहे हैं। क्रंची बाइट्स बड़ा पैक 35 पेटी का स्कीम क्लेम डाल दीजिए।"
    sie = FakeSIE(transcripts={digest: spoken})
    daava = Daava(load_world(DATA), sie, outbox=DryRunOutbox(), media=StubAudioStore({"mock://audio/v.ogg": audio}))

    res = daava.handle(voice_msg(kapso_text=None))
    assert res.status == "PENDING_APPROVAL"
    assert res.dossier is not None and res.dossier["amount"] == "525.00"
    assert any(s.get("step") == "voice" and s.get("source") == "sie_whisper" for s in res.steps)
    assert any("whisper" in (e.get("model") or "") for e in res.dossier["evidence"])


def test_pipeline_asks_when_audio_and_transcript_both_missing():
    daava = Daava(load_world(DATA), FakeSIE(), outbox=DryRunOutbox(), media=None)
    res = daava.handle(voice_msg(url=None, kapso_text=None))
    assert res.status == "ASKED" and res.reply is not None
    assert "voice note" in res.reply.text.lower()
