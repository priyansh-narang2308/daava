"""Voice note ingestion via local SIE Whisper with Kapso transcript fallback (DAAVA-041).

Prefers local `openai/whisper-large-v3-turbo` when audio bytes are reachable so the
transcript carries `TranscriptSource.SIE_WHISPER` and segment timestamps. Falls back to
Kapso's delivered `message.kapso.transcript` if media is absent/expired or SIE fails.
Never fabricates a transcript when neither source yields text.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from ..models.evidence import Provenance, Source, sha256_hex
from ..models.message import InboundMessage, TranscriptSource
from ..sie.client import AUDIO_FORMATS, Perception, SIEError

MAX_AUDIO_BYTES = 16 * 1024 * 1024  # 16 MB (WhatsApp Cloud audio ceiling)
_MIME_TO_FMT = {
    "audio/ogg": "ogg",
    "application/ogg": "ogg",
    "audio/opus": "opus",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/mp4": "m4a",
    "audio/m4a": "m4a",
    "audio/x-m4a": "m4a",
    "audio/flac": "flac",
    "audio/aac": "aac",
}


class MediaFetcher(Protocol):
    def fetch(self, url: str) -> bytes: ...


class UnsupportedAudioError(ValueError):
    pass


@dataclass(frozen=True)
class VoiceResolution:
    text: str | None
    source: TranscriptSource | None
    provenance: Provenance | None
    sha256: str | None = None
    duration_ms: int | None = None
    language: str | None = None
    segments: tuple[dict[str, Any], ...] = ()
    error: str | None = None


def audio_format_for(content_type: str | None, filename: str | None) -> str:
    """Resolve a supported audio container format from MIME type or filename."""
    if content_type:
        mime = content_type.split(";", 1)[0].strip().lower()
        if mime in _MIME_TO_FMT:
            return _MIME_TO_FMT[mime]
    if filename and "." in filename:
        ext = filename.rsplit(".", 1)[-1].strip().lower()
        if ext in AUDIO_FORMATS:
            return ext
    raise UnsupportedAudioError(f"unsupported audio type content_type={content_type!r} filename={filename!r}")


def resolve_voice(
    msg: InboundMessage,
    sie: Perception,
    media: MediaFetcher | None = None,
    *,
    prefer_sie: bool = True,
) -> VoiceResolution:
    """Transcribe an inbound voice message, or fall back to Kapso's transcript."""
    sie_err: str | None = None
    if prefer_sie and media is not None and msg.raw.media_url and not msg.media_expired(msg.received_at):
        try:
            fmt = audio_format_for(msg.raw.content_type, msg.raw.filename)
            raw_bytes = media.fetch(msg.raw.media_url)
            if not raw_bytes:
                raise ValueError("empty audio download")
            if len(raw_bytes) > MAX_AUDIO_BYTES:
                raise ValueError(f"audio exceeds {MAX_AUDIO_BYTES} bytes limit")
            digest = sha256_hex(raw_bytes)
            tr = sie.transcribe(raw_bytes, fmt=fmt, granularities=["segment"])
            if tr.text:
                return VoiceResolution(
                    text=tr.text,
                    source=TranscriptSource.SIE_WHISPER,
                    provenance=sie.provenance("transcribe"),
                    sha256=digest,
                    duration_ms=tr.duration_ms,
                    language=tr.language,
                    segments=tr.segments,
                )
            sie_err = "empty transcript from SIE Whisper"
        except (SIEError, UnsupportedAudioError, OSError, ValueError) as exc:
            sie_err = f"{type(exc).__name__}: {str(exc)[:180]}"

    if msg.text and msg.transcript_source is TranscriptSource.KAPSO:
        return VoiceResolution(
            text=msg.text,
            source=TranscriptSource.KAPSO,
            provenance=Provenance(source=Source.KAPSO),
            sha256=msg.raw.sha256,
            error=sie_err,
        )

    return VoiceResolution(
        text=None,
        source=None,
        provenance=None,
        error=sie_err or ("media URL expired" if msg.media_expired(msg.received_at) else "no audio or transcript"),
    )
