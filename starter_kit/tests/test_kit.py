"""Offline tests: no network, fake perception, scripted planner. Run: uv run pytest -q"""
import datetime as dt
import json
import os
import random

os.environ["KIT_PERCEPTION"] = "fake"
os.environ["KIT_PLANNER"] = "scripted"

import pytest  # noqa: E402

from kit import evals, india, mocks  # noqa: E402
from kit.agent import Agent  # noqa: E402
from kit.llm import ScriptedPlanner  # noqa: E402
from kit.retrieval import BM25, HybridIndex, rrf  # noqa: E402
from kit.sie import Perception  # noqa: E402
from kit.tools import ToolRegistry  # noqa: E402

FAKE = Perception("fake")


# ------------------------------------------------------------------ india
def _aadhaar(rng):
    body = str(rng.randint(2, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(10))
    return body + india.verhoeff_digit(body)


def _gstin(rng):
    L = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    first14 = f"{rng.randint(1, 37):02d}" + "".join(rng.choice(L) for _ in range(3)) + "C" + rng.choice(L) \
        + "".join(str(rng.randint(0, 9)) for _ in range(4)) + rng.choice(L) + str(rng.randint(1, 9)) + "Z"
    return first14 + india.gstin_check_char(first14)


def test_checksums_roundtrip():
    rng = random.Random(1)
    for _ in range(200):
        a, g = _aadhaar(rng), _gstin(rng)
        assert india.is_aadhaar(a) and india.is_gstin(g)
        bad = a[:-1] + str((int(a[-1]) + 1) % 10)
        assert not india.is_aadhaar(bad)


def test_pii_redaction_with_checksum():
    rng = random.Random(2)
    a = _aadhaar(rng)
    txt = f"aadhaar {a[:4]} {a[4:8]} {a[8:]}, phone +91 98765 43210, upi ramesh@okaxis, id 234567890123"
    red, spans = india.redact(txt)
    labels = [s["label"] for s in spans]
    assert "aadhaar" in labels and "phone" in labels and "upi" in labels
    assert a[:4] not in red and "98765" not in red
    if not india.is_aadhaar("234567890123"):
        assert "234567890123" in red  # invalid checksum is NOT flagged


@pytest.mark.parametrize("s,v", [("₹2,50,000", 250000), ("2.5 lakh", 250000), ("dhai lakh", 250000),
                                  ("25k", 25000), ("1 lakh 20 hazaar", 120000), ("३००० रुपये", 3000),
                                  ("1.2 crore", 12000000), ("Rs. 450", 450)])
def test_parse_amount(s, v):
    assert india.parse_amount(s) == v


def test_parse_amount_rejects_garbage():
    assert india.parse_amount("kal milte hain") is None


def test_fmt_inr():
    assert india.fmt_inr(1234567) == "₹12,34,567"
    assert india.fmt_inr(999) == "₹999"
    assert india.fmt_inr(100000.5) == "₹1,00,000.50"


def test_resolve_date():
    ref = dt.date(2026, 11, 10)  # Tuesday
    assert india.resolve_date("kal", ref) == dt.date(2026, 11, 11)
    assert india.resolve_date("kal", ref, past=True) == dt.date(2026, 11, 9)
    assert india.resolve_date("Friday", ref) == dt.date(2026, 11, 13)
    assert india.resolve_date("next Friday", ref) == dt.date(2026, 11, 20)
    assert india.resolve_date("05/12/2026", ref) == dt.date(2026, 12, 5)
    assert india.resolve_date("15 tarikh", ref) == dt.date(2026, 11, 15)
    assert india.resolve_date("month end", ref) == dt.date(2026, 11, 30)
    assert india.resolve_date("someday", ref) is None


def test_script_of():
    assert india.script_of("refund chahiye") == "latin"
    assert india.script_of("रिफंड चाहिए") == "devanagari"
    assert india.script_of("refund चाहिए") == "mixed"


# ------------------------------------------------------------------ tools / retrieval
def test_tool_schema_and_validation():
    reg = ToolRegistry()

    @reg.tool
    def add(a: int, b: int = 2) -> int:
        """Add numbers.

        Args:
            a: first.
            b: second.
        """
        return a + b

    d = reg.definitions()[0]
    assert d["input_schema"]["required"] == ["a"] and d["input_schema"]["properties"]["a"]["description"] == "first."
    assert reg.run("add", {"a": 1}) == 3
    with pytest.raises(ValueError):
        reg.run("add", {"a": 1, "c": 3})


def test_bm25_and_rrf():
    b = BM25(["refund policy seven days", "delivery delay", "refund manager approval"])
    s = b.scores("refund")
    assert s[1] == 0 and s[0] > 0 and s[2] > 0
    assert list(rrf([[0, 1], [1, 0]]).keys()) == [0, 1]


def test_hybrid_index_fake():
    docs = [{"id": "a", "text": "refund within 7 days"}, {"id": "b", "text": "support hours 9 to 7"}]
    hits = HybridIndex(docs, perception=FAKE).search("refund", k=1)
    assert hits[0]["id"] == "a" and "why" in hits[0]


# ------------------------------------------------------------------ agent + verifiers
def test_agent_scripted_with_verifier_and_trace(tmp_path, monkeypatch):
    reg = ToolRegistry()

    @reg.tool
    def echo(x: str) -> str:
        """Echo."""
        return x

    def ok_verifier(tr):
        return ("hello" in tr.final, "contains hello")

    agent = Agent("sys", reg, planner=ScriptedPlanner(lambda t: [("echo", {"x": t})], lambda t, o: o[0]),
                  verifiers=[ok_verifier])
    tr = agent.run("hello", save=False)
    assert tr.status == "done" and tr.final == "hello"
    kinds = [s.kind for s in tr.steps]
    assert kinds == ["plan", "tool", "verify"]
    tr2 = agent.run("bye", save=False)
    assert tr2.status == "failed"


def test_tool_error_is_captured():
    reg = ToolRegistry()

    @reg.tool
    def boom() -> str:
        """Fail."""
        raise RuntimeError("nope")

    agent = Agent("s", reg, planner=ScriptedPlanner(lambda t: [("boom", {})], lambda t, o: str(o)))
    tr = agent.run("x", save=False)
    assert tr.steps[1].ok is False and "nope" in tr.steps[1].meta["error"]


def test_example_agent_offline():
    from examples import kb_agent
    kb_agent._index = HybridIndex(kb_agent.DOCS, perception=FAKE)
    tr = kb_agent.make_agent("scripted").run("Customer 9876543210 wants a refund of 12 hazaar", save=False)
    assert tr.status == "done", tr.to_dict()
    assert "9876543210" not in tr.final and "₹12,000" in tr.final


# ------------------------------------------------------------------ evals
def test_eval_runner_and_markdown(tmp_path, monkeypatch):
    monkeypatch.setattr(evals, "RESULTS", tmp_path)
    rows = [{"id": i, "input": s, "expected": v, "lang": l} for i, (s, v, l) in
            enumerate([("2 lakh", 200000, "en"), ("दो लाख", 200000, "hi"), ("5k", 5000, "en")])]
    reps = evals.ablation(rows, {"rules": india.parse_amount, "zero": lambda x: 0}, evals.exact_match)
    assert reps[0]["overall"]["score"] == pytest.approx(2 / 3) and reps[1]["overall"]["score"] == 0
    assert reps[0]["by_lang"]["hi"]["n"] == 1
    md = evals.to_markdown(reps)
    assert "| rules | 3 |" in md and list(tmp_path.iterdir())


def test_field_f1_micro():
    s = [evals.field_f1({"amt": [1, 2]}, {"amt": [1]}), evals.field_f1({"amt": []}, {"amt": [3]})]
    agg = evals._aggregate(s)["amt"]
    assert agg["support"] == 2 and agg["p"] == 0.5 and agg["r"] == 0.5


# ------------------------------------------------------------------ mocks / kapso
def test_kapso_signature_dedupe_and_parse():
    ev = mocks.fake_kapso_event("bhai 5k bhej do", transcript=True)
    raw = json.dumps({"batch": True, "data": [ev["data"]]}).encode()
    sig = mocks.sign(raw, "s3cret")
    assert mocks.verify_signature(raw, sig, "s3cret") and not mocks.verify_signature(raw, sig, "other")
    assert not mocks.verify_signature(raw + b" ", sig, "s3cret")
    parsed = mocks.parse_webhook(raw)
    assert parsed[0]["text"] == "bhai 5k bhej do" and parsed[0]["is_transcript"]
    d = mocks.Deduper()
    assert d.first_time("k1") and not d.first_time("k1")


def test_mock_api_failures_and_retry():
    api = mocks.MockAPI("bank", {"bal": {"a": 5}}, fail_rate=0.5, seed=3)

    @api.endpoint
    def bal(acct):
        return api.data["bal"][acct]

    r = mocks.with_retries(bal, attempts=10, backoff_s=0)("a")
    assert r == 5 and len(api.calls) >= 1


def test_server_endpoints(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from app import server
    from examples import kb_agent
    kb_agent._index = HybridIndex(kb_agent.DOCS, perception=FAKE)
    monkeypatch.setenv("KAPSO_WEBHOOK_SECRET", "s3cret")
    c = TestClient(server.app)
    r = c.post("/api/run", json={"task": "refund of 2 lakh?", "planner": "scripted"})
    assert r.status_code == 200 and r.json()["status"] == "done"
    raw = json.dumps(mocks.fake_kapso_event("refund kitne din me?")).encode()
    h = {"X-Webhook-Signature": mocks.sign(raw, "s3cret"), "X-Idempotency-Key": "abc", "content-type": "application/json"}
    assert c.post("/webhooks/kapso", content=raw, headers={**h, "X-Webhook-Signature": "bad"}).status_code == 401
    monkeypatch.setattr(server, "AGENT_FACTORY", lambda p=None: kb_agent.make_agent("scripted"))
    assert c.post("/webhooks/kapso", content=raw, headers=h).json()["status"] == "ok"
    assert c.post("/webhooks/kapso", content=raw, headers=h).json()["status"] == "duplicate"


# ------------------------------------------------------------------ drill gaps: cluster + approvals
def test_cluster_and_pairwise_f1():
    from kit.retrieval import cluster
    texts = ["disk full on db-1", "disk full on db-1 again", "payment API 500 errors", "payment API 500 errors spike"]
    groups = cluster(texts, threshold=0.6, perception=FAKE)
    assert sorted(map(sorted, groups)) == [[0, 1], [2, 3]]
    assert evals.pairwise_f1(groups, {0: "a", 1: "a", 2: "b", 3: "b"})["f1"] == 1.0


def test_approval_gate():
    from kit.approvals import ApprovalGate
    sent = []
    g = ApprovalGate()
    g.register("send", lambda to, qty: sent.append((to, qty)) or "sent")
    rid = g.request("send", {"to": "S1", "qty": 5}, reason="low stock")
    assert sent == [] and len(g.pending()) == 1
    assert g.approve(rid, by="owner") == "sent" and sent == [("S1", 5)]
    with pytest.raises(ValueError):
        g.approve(rid, by="owner")          # no double execution
    r2 = g.request("send", {"to": "S2", "qty": 1})
    g.reject(r2, by="owner", note="not now")
    assert g.items[r2].status == "rejected" and len(sent) == 1


# ------------------------------------------------------------------ free local planner (Ollama), stubbed
def test_local_planner_loop(monkeypatch):
    from kit.llm import LocalPlanner
    reg = ToolRegistry()

    @reg.tool
    def double(x: int) -> int:
        """Double a number."""
        return 2 * x

    replies = iter([
        {"message": {"content": "", "tool_calls": [{"function": {"name": "double", "arguments": {"x": 21}}}]}},
        {"message": {"content": "The answer is 42."}, "done_reason": "stop"},
    ])
    seen = []
    lp = LocalPlanner(model="stub")
    monkeypatch.setattr(lp, "_chat", lambda msgs, tools: seen.append([m["role"] for m in msgs]) or next(replies))
    tr = Agent("sys", reg, planner=lp).run("double 21", save=False)
    assert tr.status == "done" and tr.final == "The answer is 42." and tr.usd == 0.0
    assert seen[1] == ["system", "user", "assistant", "tool"]
    assert [s.kind for s in tr.steps] == ["plan", "tool", "plan"]


def test_default_planner_is_free():
    from kit.config import Settings
    assert Settings().planner in ("local", "scripted")    # never 'claude' by default (zero-spend policy)
