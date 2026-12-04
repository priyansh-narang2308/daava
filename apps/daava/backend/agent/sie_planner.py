"""Tool-use planner on an SIE Serverless LLM (opt-in, paid, metered).

Same contract as `kit.llm.LocalPlanner`: the model only chooses tools and writes a short
final note. Money, dates, matches and replies still come from deterministic tools and are
checked by the 6 fail-closed verifiers. Every call is charged against a shared SpendMeter;
when the budget is used up, or the service fails, the trace fails and the claim goes ON_HOLD.
"""
from __future__ import annotations

import json
from typing import Any

from kit.llm import run_tool
from kit.telemetry import Step, Timer, Trace
from kit.tools import ToolRegistry

from ..sie.spend import USD_PER_CREDIT, BudgetExhausted, SpendMeter

DEFAULT_PLANNER_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash-1017"


def _as_dict(resp: Any) -> dict:
    if isinstance(resp, dict):
        return resp
    if hasattr(resp, "model_dump"):
        return resp.model_dump()
    return dict(resp.__dict__)


class SIEServerlessPlanner:
    """OpenAI-style tool loop over `SIEClient.chat_completions`."""

    def __init__(
        self,
        api_key: str,
        meter: SpendMeter,
        *,
        model: str = DEFAULT_PLANNER_MODEL,
        base_url: str = "https://api.superlinked.com",
        timeout_s: float = 300,
        max_tokens: int = 768,
        max_tool_chars: int = 1200,
        client: Any = None,
    ):
        self.model, self.meter, self.max_tokens = model, meter, max_tokens
        self.max_tool_chars = max_tool_chars
        if client is None:
            from sie_sdk import SIEClient  # imported lazily: optional dependency

            client = SIEClient(base_url=base_url, api_key=api_key, timeout_s=timeout_s)
        self.client = client

    def run(self, trace: Trace, system: str, reg: ToolRegistry, messages: list[dict], max_steps: int) -> list[dict]:
        tools = [
            {"type": "function", "function": {"name": t["name"], "description": t["description"],
                                              "parameters": t["input_schema"]}}
            for t in reg.definitions()
        ]
        if not messages or messages[0].get("role") != "system":
            messages.insert(0, {"role": "system", "content": system})
        for _ in range(max_steps):
            try:
                self.meter.check()
                with Timer() as t:
                    resp = _as_dict(self.client.chat_completions(
                        model=self.model, messages=messages, tools=tools,
                        max_tokens=self.max_tokens, temperature=0,
                    ))
            except BudgetExhausted as e:
                trace.add(Step(kind="error", name="planner", ok=False, output=str(e)))
                trace.status = "failed"
                return messages
            except Exception as e:  # noqa: BLE001  any service failure fails closed
                trace.add(Step(kind="error", name="planner", ok=False,
                               output=f"SIE Serverless planner failed: {type(e).__name__}: {str(e)[:300]}"))
                trace.status = "failed"
                return messages
            req = resp.get("request") or {}
            credits = float(req.get("credits_debited") or 0)
            self.meter.charge(credits)
            usage = resp.get("usage") or {}
            msg = (resp.get("choices") or [{}])[0].get("message") or {}
            calls = msg.get("tool_calls") or []
            text = (msg.get("content") or "").strip()
            trace.add(Step(
                kind="plan", name="sie-serverless",
                output={"text": text[:2000], "tool_calls": [
                    {"name": c["function"]["name"], "input": c["function"].get("arguments")} for c in calls]},
                ms=t.ms, usd=round(credits * USD_PER_CREDIT, 8),
                meta={"model": f"sie-serverless:{self.model}", "credits_debited": credits,
                      "served_by": req.get("served_by"), "in_tokens": usage.get("prompt_tokens"),
                      "out_tokens": usage.get("completion_tokens")},
            ))
            messages.append({"role": "assistant", "content": msg.get("content") or "",
                             **({"tool_calls": calls} if calls else {})})
            if not calls:
                trace.final, trace.status = text, "done"
                return messages
            for i, c in enumerate(calls):
                raw = c["function"].get("arguments") or {}
                if isinstance(raw, str):
                    try:
                        args = json.loads(raw) if raw.strip() else {}
                    except json.JSONDecodeError:
                        args = {"_raw": raw}
                else:
                    args = raw
                r = run_tool(trace, reg, c.get("id") or f"q{i}", c["function"]["name"], args)
                content = r["content"]
                if len(content) > self.max_tool_chars:  # keep the context small; full output stays in the trace
                    content = content[: self.max_tool_chars] + " …[truncated]"
                messages.append({"role": "tool", "tool_call_id": c.get("id") or f"q{i}",
                                 "content": ("ERROR: " if r.get("is_error") else "") + content})
        trace.status = "max_steps"
        return messages
