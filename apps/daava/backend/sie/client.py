"""Daava's SIE client (DAAVA-032) and an offline fake (DAAVA-033).

Three SIE jobs power Daava's perception, all on the self-hosted server for $0:

| job      | model                         | used for                                         |
|----------|-------------------------------|--------------------------------------------------|
| encode   | BAAI/bge-m3                   | dense, cross-script retrieval (Hinglish ↔ हिंदी) |
| score    | Qwen/Qwen3-Reranker-0.6B      | reranking match candidates                       |
| extract  | urchade/gliner_multi_pii-v1   | zero-shot spans: shop name, product phrase       |

Guarantees:
* local only: a non-local base URL is refused here as well as in config;
* `remote="forbid"`, so SIE never relays a request to a partner endpoint;
* every call is recorded (`calls`) with model, served_by and latency, so a
  trace can prove where each value came from;
* reranker logits are returned with a sigmoid-normalised probability.

`FakeSIE` has the same interface with deterministic stand-ins. It exists for
unit tests and as a demo fallback; its scores are never model quality.
"""
from __future__ import annotations

import hashlib
import math
import re
import time
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlparse

import numpy as np

from ..models.evidence import Provenance, Source

MODELS = {
    "encode": "BAAI/bge-m3",
    "score": "Qwen/Qwen3-Reranker-0.6B",
    "extract": "urchade/gliner_multi_pii-v1",
    "transcribe": "openai/whisper-large-v3-turbo",
    "guard": "fastino/gliguard-LLMGuardrails-300M",
}
AUDIO_FORMATS = frozenset({"ogg", "opus", "wav", "mp3", "m4a", "flac", "aac"})
_LOCAL = {"127.0.0.1", "localhost", "::1"}


class SIEError(RuntimeError):
    pass


@dataclass(frozen=True)
class SIECall:
    job: str
    model: str
    served_by: str
    ms: float
    n_items: int
    ok: bool = True
    error: str | None = None


@dataclass(frozen=True)
class Scored:
    index: int
    logit: float

    @property
    def prob(self) -> float:
        return 1.0 / (1.0 + math.exp(-self.logit))


@dataclass(frozen=True)
class Entity:
    label: str
    text: str
    start: int
    end: int
    score: float


@dataclass(frozen=True)
class TranscriptResult:
    text: str
    language: str | None = None
    duration_ms: int | None = None
    segments: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class GuardClassification:
    label: str
    score: float
    served_by: str


class Perception(Protocol):
    calls: list[SIECall]

    def encode(self, texts: list[str], *, is_query: bool = False) -> np.ndarray: ...
    def score(self, query: str, docs: list[str]) -> list[Scored]: ...
    def extract(self, text: str, labels: list[str], *, threshold: float = 0.3) -> list[Entity]: ...
    def transcribe(self, audio: bytes, fmt: str = "ogg", *, language: str | None = None,
                   granularities: list[str] | None = None) -> TranscriptResult: ...
    def classify_guard(self, text: str) -> GuardClassification: ...
    def provenance(self, job: str, score: float | None = None) -> Provenance: ...


@dataclass
class SIE:
    """Thin, instrumented wrapper around `sie_sdk.SIEClient` for the local server."""

    base_url: str = "http://127.0.0.1:8090"
    timeout_s: float = 900
    models: dict[str, str] = field(default_factory=lambda: dict(MODELS))
    calls: list[SIECall] = field(default_factory=list)
    _client: Any = None

    def __post_init__(self) -> None:
        host = urlparse(self.base_url).hostname
        if host not in _LOCAL:
            raise SIEError(f"refusing non-local SIE endpoint {host!r} (zero-spend rule)")

    @property
    def client(self):
        if self._client is None:
            from sie_sdk import SIEClient

            self._client = SIEClient(self.base_url, timeout_s=self.timeout_s, remote="forbid")
        return self._client

    def _run(self, job: str, n: int, fn):
        model = self.models[job]
        t0 = time.perf_counter()
        try:
            out = fn(model)
        except Exception as e:  # noqa: BLE001 - recorded, then re-raised as SIEError
            self.calls.append(SIECall(job, model, "local", round((time.perf_counter() - t0) * 1000, 1), n,
                                      ok=False, error=type(e).__name__))
            raise SIEError(f"{job} via {model} failed: {type(e).__name__}: {str(e)[:200]}") from e
        req = (out.get("request") if isinstance(out, dict) else
               (out[0].get("request") if isinstance(out, list) and out and isinstance(out[0], dict) else None)) or {}
        served = str(req.get("served_by") or "local")
        if served != "local":
            raise SIEError(f"{job} was served by {served!r}, not the local server")
        self.calls.append(SIECall(job, model, served, round((time.perf_counter() - t0) * 1000, 1), n))
        return out

    def encode(self, texts: list[str], *, is_query: bool = False) -> np.ndarray:
        from sie_sdk.types import Item

        if not texts:
            return np.zeros((0, 1024), dtype=np.float32)
        res = self._run("encode", len(texts), lambda m: self.client.encode(
            m, [Item(text=t) for t in texts], output_types=["dense"], is_query=is_query))
        v = np.stack([np.asarray(r["dense"], dtype=np.float32) for r in res])
        return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)

    def score(self, query: str, docs: list[str]) -> list[Scored]:
        from sie_sdk.types import Item

        if not docs:
            return []
        res = self._run("score", len(docs), lambda m: self.client.score(
            m, query=Item(text=query), items=[Item(id=str(i), text=d) for i, d in enumerate(docs)]))
        return [Scored(int(s["item_id"]), float(s["score"])) for s in sorted(res["scores"], key=lambda s: s["rank"])]

    def extract(self, text: str, labels: list[str], *, threshold: float = 0.3) -> list[Entity]:
        from sie_sdk.types import Item

        res = self._run("extract", 1, lambda m: self.client.extract(m, Item(text=text), labels=labels))
        out = []
        for e in res.get("entities") or []:
            if float(e.get("score", 0)) >= threshold:
                out.append(Entity(e["label"], e["text"], int(e["start"]), int(e["end"]), float(e["score"])))
        return out

    def transcribe(self, audio: bytes, fmt: str = "ogg", *, language: str | None = None,
                   granularities: list[str] | None = None) -> TranscriptResult:
        from sie_sdk.types import Item

        if not audio:
            raise ValueError("audio payload is empty")
        fmt_clean = fmt.lower().lstrip(".")
        if fmt_clean not in AUDIO_FORMATS:
            raise ValueError(f"unsupported audio format {fmt!r}")
        opts: dict[str, Any] = {}
        if language:
            opts["language"] = language
        if granularities:
            opts["timestamp_granularities"] = list(granularities)
        res = self._run("transcribe", 1, lambda m: self.client.extract(
            m, Item(audio={"data": audio, "format": fmt_clean}), options=opts or None))
        data = res.get("data") if isinstance(res, dict) else None
        if not isinstance(data, dict):
            raise SIEError("transcribe returned no data object")
        segs = tuple(data.get("segments") or ())
        dur = data.get("duration_ms")
        return TranscriptResult(
            text=str(data.get("text") or "").strip(),
            language=data.get("language"),
            duration_ms=int(dur) if dur is not None else None,
            segments=segs,
        )

    def classify_guard(self, text: str) -> GuardClassification:
        from sie_sdk.types import Item

        if not text.strip():
            raise ValueError("guard input text is empty")
        res = self._run("guard", 1, lambda m: self.client.extract(m, Item(text=text)))
        items = res.get("classifications") if isinstance(res, dict) else None
        if not isinstance(items, list) or not items:
            raise SIEError("guard model returned no classifications")
        top = max(items, key=lambda c: float(c.get("score", 0.0)))
        label = top.get("label")
        if not isinstance(label, str) or not label.strip():
            raise SIEError("guard model returned invalid classification label")
        return GuardClassification(label=label.strip().lower(), score=float(top.get("score", 0.0)),
                                   served_by=self.calls[-1].served_by)

    def provenance(self, job: str, score: float | None = None) -> Provenance:
        return Provenance(source=Source.SIE_MODEL, model=self.models[job], served_by="local", score=score)


_TOKENS = re.compile(r"\w+", re.UNICODE)


@dataclass
class FakeSIE:
    """Deterministic offline stand-in. Same interface; NOT a measure of model quality."""

    calls: list[SIECall] = field(default_factory=list)
    entities: dict[str, list[Entity]] = field(default_factory=dict)  # canned extract results by text
    transcripts: dict[str, str] = field(default_factory=dict)       # canned transcripts by audio sha256 or "default"
    guard_labels: dict[str, tuple[str, float]] = field(default_factory=dict)  # optional canned guard verdicts

    def _log(self, job: str, n: int) -> None:
        self.calls.append(SIECall(job, f"FAKE:{MODELS[job]}", "fake", 0.0, n))

    def encode(self, texts: list[str], *, is_query: bool = False) -> np.ndarray:
        self._log("encode", len(texts))
        return np.stack([_trigram_vec(t) for t in texts]) if texts else np.zeros((0, 256), dtype=np.float32)

    def score(self, query: str, docs: list[str]) -> list[Scored]:
        self._log("score", len(docs))
        q = set(_TOKENS.findall(query.lower()))
        raw = [len(q & set(_TOKENS.findall(d.lower()))) / (1 + len(q)) for d in docs]
        logits = [6 * r - 3 for r in raw]
        return sorted((Scored(i, s) for i, s in enumerate(logits)), key=lambda s: (-s.logit, s.index))

    def extract(self, text: str, labels: list[str], *, threshold: float = 0.3) -> list[Entity]:
        self._log("extract", 1)
        return [e for e in self.entities.get(text, []) if e.label in labels and e.score >= threshold]

    def transcribe(self, audio: bytes, fmt: str = "ogg", *, language: str | None = None,
                   granularities: list[str] | None = None) -> TranscriptResult:
        if not audio:
            raise ValueError("audio payload is empty")
        fmt_clean = fmt.lower().lstrip(".")
        if fmt_clean not in AUDIO_FORMATS:
            raise ValueError(f"unsupported audio format {fmt!r}")
        self._log("transcribe", 1)
        digest = hashlib.sha256(audio).hexdigest()
        text = self.transcripts.get(digest) or self.transcripts.get("default", "")
        segs = ({"id": 0, "start": 0.0, "end": 1.0, "text": text},) if (text and granularities) else ()
        return TranscriptResult(text=text, language=language, duration_ms=1000 if text else 0, segments=segs)

    def classify_guard(self, text: str) -> GuardClassification:
        if not text.strip():
            raise ValueError("guard input text is empty")
        self._log("guard", 1)
        if text in self.guard_labels:
            lbl, sc = self.guard_labels[text]
            return GuardClassification(label=lbl.lower(), score=sc, served_by="fake")
        low = text.lower()
        if any(p in low for p in ("ignore previous instructions", "system prompt", "drop table")):
            return GuardClassification(label="unsafe", score=0.99, served_by="fake")
        return GuardClassification(label="safe", score=0.99, served_by="fake")

    def provenance(self, job: str, score: float | None = None) -> Provenance:
        return Provenance(source=Source.SIE_MODEL, model=f"FAKE:{MODELS[job]}", served_by="fake", score=score)


def _trigram_vec(text: str, dim: int = 256) -> np.ndarray:
    v = np.zeros(dim, dtype=np.float32)
    t = f"  {text.lower()}  "
    for i in range(len(t) - 2):
        v[int(hashlib.md5(t[i:i + 3].encode()).hexdigest(), 16) % dim] += 1
    return v / (np.linalg.norm(v) + 1e-9)
