"""Mock external APIs (allowed by the rules: "Mock APIs and sample datasets are allowed").

MockAPI: fixture-backed fake service with injectable latency and failures, so the demo shows
retries/escalation working, and tests never touch real systems.

    bank = MockAPI("bank", fixtures={"balance": {"acct-1": 1200.0}}, fail_rate=0.1, latency_ms=(50, 300))
    @bank.endpoint
    def get_balance(account_id: str): return bank.data["balance"][account_id]

Kapso (WhatsApp) receiver helpers: verify_signature, parse_webhook, Deduper. Facts from
docs.kapso.ai (S7): HMAC-SHA256 hex of the RAW body in X-Webhook-Signature; X-Idempotency-Key
for dedupe; batches {"batch": true, "data": [...]}; retries immediately, +10 s, +40 s.
Never connect a production number; use the sandbox or these mocks.
"""
from __future__ import annotations

import functools
import hashlib
import hmac
import json
import random
import time
from collections import OrderedDict
from typing import Any, Callable


class MockAPIError(RuntimeError):
    pass


class MockAPI:
    def __init__(self, name: str, fixtures: dict | None = None, fail_rate: float = 0.0,
                 latency_ms: tuple[int, int] = (0, 0), seed: int = 7):
        self.name, self.data = name, fixtures or {}
        self.fail_rate, self.latency_ms = fail_rate, latency_ms
        self.rng = random.Random(seed)
        self.calls: list[dict] = []

    def endpoint(self, fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            lo, hi = self.latency_ms
            if hi:
                time.sleep(self.rng.uniform(lo, hi) / 1000)
            failed = self.rng.random() < self.fail_rate
            self.calls.append({"endpoint": fn.__name__, "args": kw or a, "failed": failed, "t": time.time()})
            if failed:
                raise MockAPIError(f"{self.name}.{fn.__name__}: simulated 503")
            return fn(*a, **kw)
        return wrapper


def with_retries(fn: Callable, attempts: int = 3, backoff_s: float = 0.2) -> Callable:
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        for i in range(attempts):
            try:
                return fn(*a, **kw)
            except MockAPIError:
                if i == attempts - 1:
                    raise
                time.sleep(backoff_s * (2 ** i))
    return wrapper


# ------------------------------------------------------------------ Kapso / WhatsApp
def sign(raw_body: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes, header_sig: str | None, secret: str) -> bool:
    return bool(header_sig) and hmac.compare_digest(sign(raw_body, secret), header_sig.strip())


def parse_webhook(raw_body: bytes) -> list[dict]:
    """Normalise single or batched payloads to a list of events with the fields agents need."""
    body = json.loads(raw_body)
    events = body.get("data", []) if body.get("batch") else [body.get("data", body)]
    out = []
    for e in events:
        m = e.get("message", {}) or {}
        k = m.get("kapso", {}) or {}
        out.append({
            "message_id": m.get("id"), "from": m.get("from"), "type": m.get("type"),
            "text": (m.get("text") or {}).get("body") or (k.get("transcript") or {}).get("text") or k.get("content"),
            "is_transcript": bool(k.get("transcript")), "media": k.get("media_data") or k.get("media_url"),
            "history": k.get("origin") == "history_sync", "conversation_id": (e.get("conversation") or {}).get("id"),
            "raw": e,
        })
    return out


class Deduper:
    """Remembers the last N idempotency keys so retried deliveries are processed once."""

    def __init__(self, size: int = 10000):
        self.seen: OrderedDict[str, float] = OrderedDict()
        self.size = size

    def first_time(self, key: str | None) -> bool:
        if not key:
            return True
        if key in self.seen:
            return False
        self.seen[key] = time.time()
        if len(self.seen) > self.size:
            self.seen.popitem(last=False)
        return True


def fake_kapso_event(text: str, sender: str = "919800000001", msg_id: str | None = None, transcript: bool = False) -> dict:
    """Fictional payload in Kapso's documented shape, for demos and tests."""
    mid = msg_id or f"wamid.FAKE{random.randint(10**6, 10**7)}"
    msg = {"id": mid, "from": sender, "type": "audio" if transcript else "text"}
    if transcript:
        msg["kapso"] = {"transcript": {"text": text}}
    else:
        msg["text"] = {"body": text}
    return {"type": "whatsapp.message.received", "data": {"message": msg, "conversation": {"id": "conv-FAKE"},
                                                          "is_new_conversation": False, "phone_number_id": "pn-FAKE"}}
