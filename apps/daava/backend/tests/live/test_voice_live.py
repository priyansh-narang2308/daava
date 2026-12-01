"""Live check for DAAVA-041: local SIE Whisper transcription on Opus-in-Ogg voice audio."""
from __future__ import annotations

import datetime as dt
import urllib.request
from pathlib import Path

import pytest

from apps.daava.backend.ingestion.voice import resolve_voice
from apps.daava.backend.models.evidence import Source
from apps.daava.backend.models.message import (Channel, InboundMessage, KapsoMeta, MessageFormat, RawRef, Sender,
                                               TranscriptSource)
from apps.daava.backend.sie.client import SIE

pytestmark = pytest.mark.live_local
AUDIO_FILE = Path(__file__).resolve().parents[3] / "data" / "audio" / "case2_gupta_hindi.ogg"
T0 = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)


class LocalAudioStore:
    def fetch(self, url: str) -> bytes:
        assert url == "mock://audio/case2_gupta_hindi.ogg"
        return AUDIO_FILE.read_bytes()


def test_live_voice_resolution_via_local_whisper():
    try:
        urllib.request.urlopen("http://127.0.0.1:8090/v1/models", timeout=3)
    except OSError:
        pytest.skip("local SIE server not running")

    msg = InboundMessage(
        id="wa:wamid.LIVEVOICE",
        channel=Channel.WHATSAPP,
        format=MessageFormat.VOICE,
        received_at=T0,
        sender=Sender(phone="919800000102"),
        raw=RawRef(
            doc_id="kapso:wamid.LIVEVOICE",
            content_type="audio/ogg; codecs=opus",
            filename="case2_gupta_hindi.ogg",
            media_url="mock://audio/case2_gupta_hindi.ogg",
            media_url_expires_at=T0 + dt.timedelta(minutes=5),
        ),
        kapso=KapsoMeta(message_id="wamid.LIVEVOICE", conversation_id="conv-102"),
    )
    sie = SIE()
    res = resolve_voice(msg, sie, LocalAudioStore())
    assert res.source is TranscriptSource.SIE_WHISPER
    assert res.text and "गुप्ता जी" in res.text and "क्रंची बाइट्स" in res.text
    assert res.provenance is not None and res.provenance.source is Source.SIE_MODEL
    assert res.provenance.served_by == "local"
    assert res.sha256 and len(res.sha256) == 64
    assert sie.calls[-1].job == "transcribe" and sie.calls[-1].served_by == "local"
