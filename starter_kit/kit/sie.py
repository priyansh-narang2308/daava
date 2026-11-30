"""Perception layer: one object for every SIE job, with cost/latency telemetry and budget.

    from kit.sie import P
    vecs = P.embed(["text", ...])                     # dense vectors (np.ndarray)
    order = P.rerank("query", ["doc", ...])           # [(index, score), ...] best first
    label, conf = P.classify("text", {"label": "description", ...})
    fields = P.extract("text", {"amount": "money amount ...", ...})
    spans = P.pii("text")                             # [{"label","text","start","end","score"}]
    text = P.transcribe(audio_bytes, "ogg")

Backends: KIT_PERCEPTION=sie (local sie-server or Serverless, from SIE_BASE_URL) or
KIT_PERCEPTION=fake (deterministic offline stand-ins for tests and demo fallback; never
report fake numbers as model quality). Every call is logged into the active trace.
Model choices live in MODELS so an ablation can swap them in one place.
"""
from __future__ import annotations

import contextvars
import hashlib
import re
import time
from typing import Any

import numpy as np

from .config import SETTINGS
from .telemetry import Step, Trace

MODELS = {
    "embed": "BAAI/bge-m3",
    "rerank": "Qwen/Qwen3-Reranker-0.6B",
    "classify": "fastino/GLiNER2.5-Decide",           # Serverless only; local fallback below
    "classify_local": "MoritzLaurer/deberta-v3-large-zeroshot-v2.0",
    "extract": "fastino/gliner2-large-v1",
    "pii": "superlinked/pii-redact",
    "asr": "openai/whisper-large-v3-turbo",
}
# Serverless catalogue prices (USD/unit) for estimates; local server = $0
PRICE_PER_TOKEN = {"BAAI/bge-m3": 0.06e-6, "Qwen/Qwen3-Reranker-0.6B": 0.017e-6, "Qwen/Qwen3-Reranker-4B": 0.0425e-6,
                   "fastino/GLiNER2.5-Decide": 0.28e-6, "MoritzLaurer/deberta-v3-large-zeroshot-v2.0": 0.129e-6,
                   "fastino/gliner2-large-v1": 0.186e-6, "superlinked/pii-redact": 0.08e-6}

CURRENT_TRACE: contextvars.ContextVar[Trace | None] = contextvars.ContextVar("trace", default=None)


class BudgetExceeded(RuntimeError):
    pass


def _tok(text: str) -> int:
    return len(re.findall(r"\w+|[^\w\s]", text)) * 2


class Perception:
    def __init__(self, backend: str | None = None):
        self.backend = backend or SETTINGS.perception
        self._client = None
        self.spent_usd = 0.0
        self.credits = 0

    # ---------------------------------------------------------------- plumbing
    @property
    def client(self):
        if self._client is None:
            from sie_sdk import SIEClient
            kw = {} if SETTINGS.sie_local else {"api_key": SETTINGS.sie_api_key, "remote": "forbid"}
            if not SETTINGS.sie_local and SETTINGS.sie_budget_usd <= 0:
                raise RuntimeError("Serverless SIE is paid and SIE_BUDGET_USD is 0 (zero-spend policy); use the local server")
            if not SETTINGS.sie_local and not SETTINGS.sie_api_key:
                raise RuntimeError("SIE_API_KEY not set for Serverless; set SIE_BASE_URL to a local server or KIT_PERCEPTION=fake")
            self._client = SIEClient(SETTINGS.sie_base_url, timeout_s=600, **kw)
        return self._client

    def _call(self, job: str, model: str, text_for_cost: str, fn, preview: Any = None):
        est = 0.0 if (self.backend == "fake" or SETTINGS.sie_local) else _tok(text_for_cost) * PRICE_PER_TOKEN.get(model, 0.3e-6)
        if self.spent_usd + est > SETTINGS.sie_budget_usd:
            raise BudgetExceeded(f"SIE budget ${SETTINGS.sie_budget_usd} would be exceeded")
        t0 = time.perf_counter()
        out, err = None, None
        try:
            out = fn()
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {str(e)[:300]}"
        ms = round((time.perf_counter() - t0) * 1000, 1)
        meta = {"model": model if self.backend != "fake" else f"FAKE:{model}", "backend": self.backend if self.backend == "fake" else ("local" if SETTINGS.sie_local else "serverless")}
        req = None
        if isinstance(out, dict):
            req = out.get("request")
        elif isinstance(out, list) and out and isinstance(out[0], dict):
            req = out[0].get("request")
        if req:
            meta.update({k: req.get(k) for k in ("credits_debited", "served_by", "fallback_reason") if req.get(k) is not None})
            self.credits += int(req.get("credits_debited") or 0)
        self.spent_usd += est
        tr = CURRENT_TRACE.get()
        if tr is not None:
            tr.add(Step(kind="model", name=job, input=preview, output=None if err else "ok", ms=ms, usd=est, meta=meta, ok=err is None))
        if err:
            raise RuntimeError(f"{job} via {model} failed: {err}")
        return out

    # ---------------------------------------------------------------- jobs
    def embed(self, texts: list[str], is_query: bool = False, model: str | None = None) -> np.ndarray:
        m = model or MODELS["embed"]
        if self.backend == "fake":
            return np.stack([_fake_vec(t) for t in texts])
        from sie_sdk.types import Item
        res = self._call("embed", m, " ".join(texts), lambda: self.client.encode(
            m, [Item(text=t) for t in texts], output_types=["dense"], is_query=is_query), f"{len(texts)} texts")
        return np.stack([np.asarray(r["dense"], dtype=np.float32) for r in res])

    def rerank(self, query: str, docs: list[str], model: str | None = None) -> list[tuple[int, float]]:
        m = model or MODELS["rerank"]
        if not docs:
            return []
        if self.backend == "fake":
            q = set(re.findall(r"\w+", query.lower()))
            sc = [len(q & set(re.findall(r"\w+", d.lower()))) / (1 + len(q)) for d in docs]
            return sorted(enumerate(sc), key=lambda x: -x[1])
        from sie_sdk.types import Item
        res = self._call("rerank", m, query * len(docs) + " ".join(docs), lambda: self.client.score(
            m, Item(text=query), [Item(id=str(i), text=d) for i, d in enumerate(docs)]), query[:80])
        return [(int(s["item_id"]), float(s["score"])) for s in sorted(res["scores"], key=lambda s: s["rank"])]

    def classify(self, text: str, labels: dict[str, str], question: str = "Which label fits best?") -> tuple[str, float]:
        """labels: {label: description}. Returns (label, confidence)."""
        if self.backend == "fake":
            low = text.lower()
            best = max(labels, key=lambda l: sum(w in low for w in re.findall(r"\w{4,}", (l + " " + labels[l]).lower())))
            return best, 0.5
        from sie_sdk.types import Item
        m = MODELS["classify"]
        try:
            res = self._call("classify", m, text, lambda: self.client.extract(
                m, Item(text=text), output_schema={"q": {"type": "choice", "instructions": question, "criteria": labels}}), text[:80])
            d = (res.get("data") or {}).get("q", {})
            p = d.get("probabilities") or {}
            if p:
                lab = max(p, key=p.get)
                return lab, float(p[lab])
            return d.get("label"), float(d.get("score", 0.0))
        except RuntimeError:
            m = MODELS["classify_local"]  # Decide is Serverless-only; zero-shot NLI fallback
            res = self._call("classify", m, text, lambda: self.client.extract(m, Item(text=text), labels=list(labels)), text[:80])
            cl = res.get("classifications") or []
            best = max(cl, key=lambda c: c["score"]) if cl else {"label": None, "score": 0.0}
            return best["label"], float(best["score"])

    def extract(self, text: str, fields: dict[str, str]) -> dict[str, list[str]]:
        """fields: {name: description}. Returns {name: [spans...]}."""
        if self.backend == "fake":
            return {k: [] for k in fields}
        from sie_sdk.types import Item
        m = MODELS["extract"]
        schema = {"type": "object", "properties": {k: {"type": "array", "items": {"type": "string"}, "description": v} for k, v in fields.items()}}
        res = self._call("extract", m, text, lambda: self.client.extract(m, Item(text=text), output_schema=schema), text[:80])
        data = res.get("data") or {}
        out = {}
        for k in fields:
            v = data.get(k)
            v = v if isinstance(v, list) else ([] if v in (None, "") else [v])
            out[k] = [x.get("text", x) if isinstance(x, dict) else x for x in v]
        return out

    def pii(self, text: str) -> list[dict]:
        if self.backend == "fake":
            return []
        from sie_sdk.types import Item
        m = MODELS["pii"]
        res = self._call("pii", m, text, lambda: self.client.extract(m, Item(text=text)), text[:80])
        return [{k: e.get(k) for k in ("label", "text", "start", "end", "score")} for e in (res.get("entities") or [])]

    def transcribe(self, audio: bytes, fmt: str) -> str:
        if self.backend == "fake":
            return ""
        from sie_sdk.types import Item
        m = MODELS["asr"]
        res = self._call("asr", m, "", lambda: self.client.extract(m, Item(audio={"data": audio, "format": fmt}),
                                                                   options={"timestamp_granularities": ["segment"]}), f"{len(audio)} bytes")
        return " ".join(e.get("text", "") for e in (res.get("entities") or [])).strip()


def _fake_vec(text: str, dim: int = 256) -> np.ndarray:
    """Hashed bag of character trigrams. Deterministic; NOT a real embedding."""
    v = np.zeros(dim, dtype=np.float32)
    t = f"  {text.lower()}  "
    for i in range(len(t) - 2):
        v[int(hashlib.md5(t[i:i + 3].encode()).hexdigest(), 16) % dim] += 1
    return v / (np.linalg.norm(v) + 1e-9)


P = Perception()
