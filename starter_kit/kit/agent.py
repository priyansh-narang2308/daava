"""Agent = system prompt + tools + planner + verifiers, producing a Trace.

    agent = Agent(system=SYSTEM, tools=reg, verifiers=[check_totals])
    trace = agent.run("task text")

A verifier is fn(trace) -> (ok: bool, message: str). Deterministic checks (checksums,
arithmetic, schema, citations) are what make an agent trustworthy and what judges can see.
If a verifier fails and the planner supports it, the message is fed back for one repair turn.
"""
from __future__ import annotations

from typing import Callable

from .config import SETTINGS
from .llm import ClaudePlanner, LocalPlanner, ScriptedPlanner
from .sie import CURRENT_TRACE
from .telemetry import Step, Timer, Trace
from .tools import ToolRegistry

Verifier = Callable[[Trace], tuple[bool, str]]


class Agent:
    def __init__(self, system: str, tools: ToolRegistry, planner=None, verifiers: list[Verifier] | None = None,
                 repair_rounds: int = 1, max_steps: int | None = None):
        self.system, self.tools = system, tools
        if planner is None:
            if SETTINGS.planner == "local":
                planner = LocalPlanner()
            elif SETTINGS.planner == "claude":      # PAID: only when explicitly opted in
                planner = ClaudePlanner()
            else:
                raise ValueError(f"KIT_PLANNER={SETTINGS.planner!r}: pass a ScriptedPlanner explicitly")
        self.planner = planner
        self.verifiers = verifiers or []
        self.repair_rounds, self.max_steps = repair_rounds, max_steps or SETTINGS.max_steps

    def run(self, task: str | list, save: bool = True) -> Trace:
        trace = Trace(task=task if isinstance(task, str) else "[multimodal task]")
        token = CURRENT_TRACE.set(trace)
        try:
            messages = [{"role": "user", "content": task}]
            for round_ in range(self.repair_rounds + 1):
                messages = self.planner.run(trace, self.system, self.tools, messages, self.max_steps)
                if trace.status != "done":
                    break
                failures = self._verify(trace)
                if not failures:
                    break
                if round_ == self.repair_rounds or isinstance(self.planner, ScriptedPlanner):
                    trace.status = "failed"
                    break
                trace.status = "running"
                messages.append({"role": "user", "content": "Verification failed:\n- " + "\n- ".join(failures) + "\nFix the answer using the tools."})
        finally:
            CURRENT_TRACE.reset(token)
        if save:
            trace.save()
        return trace

    def _verify(self, trace: Trace) -> list[str]:
        fails = []
        for v in self.verifiers:
            with Timer() as t:
                try:
                    ok, msg = v(trace)
                except Exception as e:  # noqa: BLE001
                    ok, msg = False, f"verifier crashed: {e}"
            trace.add(Step(kind="verify", name=getattr(v, "__name__", "verifier"), output=msg, ms=t.ms, ok=ok))
            if not ok:
                fails.append(msg)
        return fails
