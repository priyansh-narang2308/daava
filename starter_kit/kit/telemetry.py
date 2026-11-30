"""Trace of one agent run: every planner turn and tool call with latency and cost.

The trace is the demo's backbone: the UI renders it, evals score it, and judges can
see exactly which model did which job at what cost.
"""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any

from .config import SETTINGS

# USD per 1M tokens (input, output) - Anthropic first-party list prices
CLAUDE_PRICES = {
    "claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.0, 40.0),
}


@dataclass
class Step:
    kind: str                 # plan | tool | model | verify | error
    name: str
    input: Any = None
    output: Any = None
    ms: float = 0.0
    usd: float = 0.0
    meta: dict = field(default_factory=dict)   # model, served_by, credits_debited, tokens, ...
    ok: bool = True


@dataclass
class Trace:
    task: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    started: float = field(default_factory=time.time)
    steps: list[Step] = field(default_factory=list)
    final: Any = None
    status: str = "running"   # running | done | failed | max_steps | refused

    def add(self, step: Step) -> Step:
        self.steps.append(step)
        return step

    @property
    def usd(self) -> float:
        return round(sum(s.usd for s in self.steps), 6)

    @property
    def ms(self) -> float:
        return round(sum(s.ms for s in self.steps), 1)

    def summary(self) -> dict:
        by = {}
        for s in self.steps:
            k = s.meta.get("model") or s.name
            d = by.setdefault(k, {"calls": 0, "ms": 0.0, "usd": 0.0})
            d["calls"] += 1
            d["ms"] = round(d["ms"] + s.ms, 1)
            d["usd"] = round(d["usd"] + s.usd, 6)
        return {"id": self.id, "status": self.status, "steps": len(self.steps), "ms": self.ms, "usd": self.usd, "by_component": by}

    def to_dict(self) -> dict:
        return {"id": self.id, "task": self.task, "status": self.status, "final": self.final,
                "summary": self.summary(), "steps": [asdict(s) for s in self.steps]}

    def save(self) -> str:
        SETTINGS.runs_dir.mkdir(exist_ok=True)
        p = SETTINGS.runs_dir / f"{time.strftime('%Y%m%d-%H%M%S')}_{self.id}.json"
        p.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False, default=str))
        return str(p)


class Timer:
    def __enter__(self):
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, *a):
        self.ms = round((time.perf_counter() - self.t0) * 1000, 1)


def claude_cost(model: str, usage) -> float:
    pin, pout = CLAUDE_PRICES.get(model, (4.0, 20.0))
    i = getattr(usage, "input_tokens", 0) or 0
    o = getattr(usage, "output_tokens", 0) or 0
    cr = getattr(usage, "cache_read_input_tokens", 0) or 0
    return (i * pin + o * pout + cr * pin * 0.1) / 1e6
