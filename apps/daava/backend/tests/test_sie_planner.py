"""Offline tests for the opt-in SIE Serverless planner (fake client, no network, $0)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from apps.daava.backend.agent.planner import run_agent_claim
from apps.daava.backend.agent.sie_planner import SIEServerlessPlanner
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.money import Money
from apps.daava.backend.sie.client import FakeSIE
from apps.daava.backend.sie.spend import SpendMeter

DATA = Path(__file__).resolve().parents[2] / "data"
TEXT = "Claim for Verma Provision: 40 cases crunchy bites, the small 75 g one."
PHONE = "919800000103"


def _call(name: str, args: dict, i: int) -> dict:
    return {"id": f"c{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


class FakeChat:
    """Replays a fixed tool plan, then a final note; records the messages it was sent."""

    def __init__(self, plan: list[tuple[str, dict]], credits: int = 20):
        self.plan, self.credits, self.sent = list(plan), credits, []

    def chat_completions(self, *, model, messages, tools, max_tokens, temperature):
        self.sent.append(list(messages))
        if self.plan:
            name, args = self.plan.pop(0)
            msg = {"role": "assistant", "content": None, "tool_calls": [_call(name, args, len(self.sent))]}
        else:
            msg = {"role": "assistant", "content": "Claim sent for approval."}
        return {"choices": [{"message": msg}], "usage": {"prompt_tokens": 100, "completion_tokens": 10},
                "request": {"credits_debited": self.credits, "served_by": "local"}}


GOOD_PLAN = [
    ("match_party", {"text": TEXT, "sender_phone": PHONE}),
    ("match_sku", {"text": TEXT}),
    ("compute_entitlement", {"party_id": "R-03", "sku_code": "KF-CB-075", "scheme_id": "SCH-KF-2026-11",
                             "claimed_qty": 40, "received_on": "2026-12-02"}),
    ("build_claim_dossier", {"party_id": "R-03", "sku_code": "KF-CB-075", "scheme_id": "SCH-KF-2026-11",
                             "claimed_qty": 40, "received_on": "2026-12-02", "lang": "en"}),
    ("draft_reply", {"kind": "pending", "lang": "en", "party_id": "R-03", "sku_code": "KF-CB-075",
                     "scheme_id": "SCH-KF-2026-11", "qty": 40, "amount": "600.00"}),
    ("request_approval", {"party_id": "R-03", "sku_code": "KF-CB-075", "received_on": "2026-12-02"}),
]


@pytest.fixture
def daava():
    return Daava(load_world(DATA), FakeSIE(), use_rerank=False)


def _planner(client, budget=0.01):
    return SIEServerlessPlanner(api_key="unused", meter=SpendMeter(budget), client=client)


def test_good_plan_passes_verifiers_and_meters_spend(daava):
    client = FakeChat(GOOD_PLAN)
    p = _planner(client)
    res = run_agent_claim(daava, TEXT, sender_phone=PHONE, mode="sie-serverless", serverless_planner=p)
    assert res["verifier_failures"] == []
    assert res["status"] == "PENDING_APPROVAL"
    assert Money(res["dossier"]["amount"]) == Money("600")
    assert res["model"] == "sie-serverless:deepseek-ai/DeepSeek-V4.1-Flash-1017"
    assert p.meter.spent_credits == 20 * 7  # 6 tool turns + the final note
    assert res["spend_usd"] == pytest.approx(140 / 100_000)


def test_filing_the_claim_does_not_trip_the_totals_verifier(daava):
    # Regression: after request_approval the ledger counts the claim; earlier steps must be
    # checked against the ledger as it stood before the claim was filed.
    res = run_agent_claim(daava, TEXT, sender_phone=PHONE, mode="sie-serverless",
                          serverless_planner=_planner(FakeChat(GOOD_PLAN)))
    assert not [f for f in res["verifier_failures"] if "total mismatch" in f["message"]]


def test_wrong_amount_in_reply_is_caught_and_fails_closed(daava):
    bad = [*GOOD_PLAN[:4], ("draft_reply", {"kind": "pending", "lang": "en", "party_id": "R-03",
                                             "sku_code": "KF-CB-075", "scheme_id": "SCH-KF-2026-11",
                                             "qty": 40, "amount": "6000.00"})]
    res = run_agent_claim(daava, TEXT, sender_phone=PHONE, mode="sie-serverless",
                          serverless_planner=_planner(FakeChat(bad)))
    assert res["status"] == "ON_HOLD"
    assert res["verifier_failures"]


def test_budget_exhausted_fails_closed(daava):
    p = _planner(FakeChat(GOOD_PLAN, credits=1000), budget=0.01)  # 1000 credits = $0.01: one call
    res = run_agent_claim(daava, TEXT, sender_phone=PHONE, mode="sie-serverless", serverless_planner=p)
    assert res["status"] == "ON_HOLD"
    assert any(s["kind"] == "error" and "budget" in str(s["output"]) for s in res["trace"]["steps"])


def test_service_error_fails_closed(daava):
    class Broken:
        def chat_completions(self, **_):
            raise ConnectionError("down")

    res = run_agent_claim(daava, TEXT, sender_phone=PHONE, mode="sie-serverless",
                          serverless_planner=_planner(Broken()))
    assert res["status"] == "ON_HOLD"


def test_long_tool_output_is_truncated_for_the_model(daava):
    client = FakeChat(GOOD_PLAN[:2])
    p = SIEServerlessPlanner(api_key="unused", meter=SpendMeter(0.01), client=client, max_tool_chars=50)
    run_agent_claim(daava, TEXT, sender_phone=PHONE, mode="sie-serverless", serverless_planner=p)
    tool_msgs = [m for m in client.sent[-1] if m["role"] == "tool"]
    assert tool_msgs and all(len(m["content"]) <= 50 + len(" …[truncated]") for m in tool_msgs)


def test_draft_reply_ask_product_lists_options_and_rejects_unknown_kind(daava):
    from apps.daava.backend.agent.tools import build_daava_tools

    reg = build_daava_tools(daava)
    out = reg.run("draft_reply", {"kind": "ask_product", "lang": "en", "options": "KF-CB-200,KF-CB-075"})
    assert "Crunchy Bites Biscuit 200 g / Crunchy Bites Biscuit 75 g" in out["text"]
    assert "₹" not in out["text"]
    with pytest.raises(ValueError):
        reg.run("draft_reply", {"kind": "ask_product", "lang": "en", "options": "KF-CB-200"})
    with pytest.raises(ValueError):
        reg.run("draft_reply", {"kind": "approve_now", "lang": "en"})


def test_missing_planner_is_rejected(daava):
    with pytest.raises(ValueError):
        run_agent_claim(daava, TEXT, mode="sie-serverless")
