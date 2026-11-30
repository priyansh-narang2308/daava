"""Planners. All own the tool loop so every turn and tool call lands in the trace.

LocalPlanner   (DEFAULT, $0): a local open model via Ollama (http://127.0.0.1:11434), runs on this Mac.
ScriptedPlanner ($0): deterministic offline planner for tests and the no-network demo fallback.
ClaudePlanner  (PAID, opt-in only): Anthropic API. Never selected unless KIT_PLANNER=claude is set
               explicitly. Project policy is zero spend, so leave it off.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Callable

from .config import SETTINGS
from .telemetry import Step, Timer, Trace, claude_cost
from .tools import ToolRegistry, to_text


class ClaudePlanner:
    def __init__(self, model: str | None = None, effort: str | None = None, max_tokens: int = 16000):
        import anthropic
        self.anthropic = anthropic
        self.client = anthropic.Anthropic()          # credentials from env / `ant auth login`
        self.model = model or SETTINGS.model
        self.effort = effort or SETTINGS.effort
        self.max_tokens = max_tokens

    def _create(self, system: str, tools: list[dict], messages: list[dict]):
        # Server-side refusal fallback on by default for claude-opus-5-5 (routes by refusal category).
        return self.client.beta.messages.create(
            model=self.model, max_tokens=self.max_tokens, system=system, tools=tools, messages=messages,
            output_config={"effort": self.effort},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        )

    def run(self, trace: Trace, system: str, reg: ToolRegistry, messages: list[dict], max_steps: int) -> list[dict]:
        tools = reg.definitions()
        for _ in range(max_steps):
            try:
                with Timer() as t:
                    resp = self._create(system, tools, messages)
            except self.anthropic.RateLimitError as e:
                trace.add(Step(kind="error", name="planner", output=f"rate limited: {e}", ok=False))
                trace.status = "failed"
                return messages
            except self.anthropic.APIStatusError as e:
                trace.add(Step(kind="error", name="planner", output=f"{e.status_code}: {e.message}", ok=False))
                trace.status = "failed"
                return messages
            except self.anthropic.APIConnectionError as e:
                trace.add(Step(kind="error", name="planner", output=f"connection: {e}", ok=False))
                trace.status = "failed"
                return messages
            text = " ".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
            calls = [b for b in resp.content if getattr(b, "type", "") == "tool_use"]
            trace.add(Step(kind="plan", name="claude", input=None,
                           output={"text": text[:2000], "tool_calls": [{"name": c.name, "input": c.input} for c in calls]},
                           ms=t.ms, usd=claude_cost(resp.model, resp.usage),
                           meta={"model": resp.model, "stop_reason": resp.stop_reason,
                                 "in_tokens": resp.usage.input_tokens, "out_tokens": resp.usage.output_tokens}))
            messages.append({"role": "assistant", "content": resp.content})   # append-only: keeps thinking blocks valid
            if resp.stop_reason == "refusal":
                trace.status, trace.final = "refused", text or "(refused)"
                return messages
            if resp.stop_reason == "pause_turn":
                continue
            if resp.stop_reason == "max_tokens":
                trace.add(Step(kind="error", name="planner", output="hit max_tokens", ok=False))
                trace.status = "failed"
                return messages
            if not calls:  # end_turn
                trace.final, trace.status = text, "done"
                return messages
            results = []
            for c in calls:  # all results go back in ONE user message
                results.append(run_tool(trace, reg, c.id, c.name, c.input))
            messages.append({"role": "user", "content": results})
        trace.status = "max_steps"
        return messages


class LocalPlanner:
    """Tool-use loop against a local Ollama model. Free: nothing leaves the machine."""

    def __init__(self, model: str | None = None, base_url: str | None = None, think: bool | None = None,
                 timeout_s: float = 600):
        self.model = model or SETTINGS.local_model
        self.base_url = (base_url or SETTINGS.ollama_url).rstrip("/")
        self.think = SETTINGS.local_think if think is None else think
        self.timeout_s = timeout_s

    def _chat(self, messages: list[dict], tools: list[dict]) -> dict:
        body = {"model": self.model, "messages": messages, "stream": False, "think": self.think,
                "options": {"temperature": 0}, "tools": [
                    {"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                      "parameters": t["input_schema"]}} for t in tools]}
        req = urllib.request.Request(f"{self.base_url}/api/chat", data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
            return json.loads(r.read())

    def run(self, trace: Trace, system: str, reg: ToolRegistry, messages: list[dict], max_steps: int) -> list[dict]:
        tools = reg.definitions()
        if not messages or messages[0].get("role") != "system":
            messages.insert(0, {"role": "system", "content": system})
        for _ in range(max_steps):
            try:
                with Timer() as t:
                    resp = self._chat(messages, tools)
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                trace.add(Step(kind="error", name="planner", ok=False,
                               output=f"local model unreachable at {self.base_url} ({e}); start it with `ollama serve`"))
                trace.status = "failed"
                return messages
            msg = resp.get("message", {})
            calls = msg.get("tool_calls") or []
            text = (msg.get("content") or "").strip()
            trace.add(Step(kind="plan", name="local", output={"text": text[:2000], "tool_calls": [
                {"name": c["function"]["name"], "input": c["function"].get("arguments")} for c in calls]},
                ms=t.ms, usd=0.0, meta={"model": f"local:{self.model}", "stop_reason": resp.get("done_reason"),
                                       "in_tokens": resp.get("prompt_eval_count"), "out_tokens": resp.get("eval_count")}))
            messages.append({"role": "assistant", "content": msg.get("content") or "", **({"tool_calls": calls} if calls else {})})
            if not calls:
                trace.final, trace.status = text, "done"
                return messages
            for i, c in enumerate(calls):
                args = c["function"].get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {"_raw": args}
                r = run_tool(trace, reg, f"l{i}", c["function"]["name"], args)
                messages.append({"role": "tool", "tool_name": c["function"]["name"],
                                 "content": ("ERROR: " if r.get("is_error") else "") + r["content"]})
        trace.status = "max_steps"
        return messages


class ScriptedPlanner:
    """plan_fn(task) -> list of (tool_name, args); finalize_fn(task, results) -> final answer."""

    def __init__(self, plan_fn: Callable[[str], list[tuple[str, dict]]], finalize_fn: Callable[[str, list[Any]], Any]):
        self.plan_fn, self.finalize_fn = plan_fn, finalize_fn

    def run(self, trace: Trace, system: str, reg: ToolRegistry, messages: list[dict], max_steps: int) -> list[dict]:
        task = messages[0]["content"] if isinstance(messages[0]["content"], str) else json.dumps(messages[0]["content"])
        plan = self.plan_fn(task)[:max_steps]
        trace.add(Step(kind="plan", name="scripted", output={"tool_calls": [{"name": n, "input": a} for n, a in plan]}, meta={"model": "scripted"}))
        outs = []
        for i, (name, args) in enumerate(plan):
            r = run_tool(trace, reg, f"s{i}", name, args)
            outs.append(None if r.get("is_error") else json.loads(r["content"]) if r["content"][:1] in "[{\"" else r["content"])
        trace.final, trace.status = self.finalize_fn(task, outs), "done"
        return messages


def run_tool(trace: Trace, reg: ToolRegistry, tool_use_id: str, name: str, args: dict) -> dict:
    with Timer() as t:
        try:
            out, ok = reg.run(name, args), True
        except Exception as e:  # noqa: BLE001  errors go back to the model, not up the stack
            out, ok = f"Error: {type(e).__name__}: {e}", False
    trace.add(Step(kind="tool", name=name, input=args, output=out if ok else None, ms=t.ms, ok=ok, meta={} if ok else {"error": out}))
    res = {"type": "tool_result", "tool_use_id": tool_use_id, "content": to_text(out)}
    if not ok:
        res["is_error"] = True
    return res
