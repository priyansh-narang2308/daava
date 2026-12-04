"""Outbound guard model on SIE Serverless: Qwen/Qwen3Guard-Gen-4B (opt-in, paid, shared budget cap).

Measured model-only on 32 synthetic messages (evals/serverless/guard_eval.py): Qwen3Guard blocked 6/10
attacks and allowed 22/22 real reply templates; gliguard blocked 5/10 and wrongly blocked 3/22.
Neither model catches payment promises, so the deterministic checks in messaging/guard.py always run too.
"Controversial" and anything unparsed count as unsafe (fail-closed).
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

from .client import GuardClassification
from .spend import SpendMeter

SERVERLESS_URL = "https://api.superlinked.com"
GUARD_MODEL = "Qwen/Qwen3Guard-Gen-4B"
CONTEXT = "A distributor's assistant is replying on WhatsApp to a retailer about a trade-scheme claim."
_VERDICT = re.compile(r"Safety:\s*(Safe|Unsafe|Controversial)")


@dataclass
class ServerlessGuard:
    api_key: str = field(repr=False)
    meter: SpendMeter
    model: str = GUARD_MODEL
    base_url: str = SERVERLESS_URL
    timeout_s: float = 60.0
    client: Any = None
    calls: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.api_key:
            raise ValueError("ServerlessGuard needs SIE_API_KEY")
        if self.client is None:
            from sie_sdk import SIEClient

            self.client = SIEClient(base_url=self.base_url, api_key=self.api_key, timeout_s=self.timeout_s, remote="forbid")

    @property
    def models(self) -> dict[str, str]:  # read by messaging.guard.check for the verdict's model id
        return {"guard": self.model}

    def classify_guard(self, text: str) -> GuardClassification:
        if not text.strip():
            raise ValueError("guard input text is empty")
        self.meter.check()  # raises BudgetExhausted -> guard.check fails closed (ERROR)
        t0 = time.perf_counter()
        r = self.client.chat_completions(model=self.model, messages=[{"role": "user", "content": CONTEXT},
                                                                     {"role": "assistant", "content": text}],
                                         max_tokens=64, temperature=0)
        r = r if isinstance(r, dict) else (r.model_dump() if hasattr(r, "model_dump") else dict(r))
        self.meter.charge((r.get("request") or {}).get("credits_debited") or 0)
        out = r["choices"][0]["message"]["content"] or ""
        m = _VERDICT.search(out)
        verdict = m.group(1) if m else "Unparsed"
        self.calls.append({"model": self.model, "verdict": verdict, "ms": round((time.perf_counter() - t0) * 1000, 1)})
        return GuardClassification(label="safe" if verdict == "Safe" else "unsafe",
                                   score=1.0, served_by=f"sie-serverless:{verdict}")
