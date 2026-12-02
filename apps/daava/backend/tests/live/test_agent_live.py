"""Live test: Ollama LocalPlanner + local SIE + 5 deterministic verifiers (DAAVA-054)."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import pytest

from apps.daava.backend.agent.planner import run_agent_claim
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.money import Money
from apps.daava.backend.sie.client import SIE

pytestmark = pytest.mark.live_local
DATA = Path(__file__).resolve().parents[3] / "data"


def test_local_ollama_agent_runs_with_local_sie_and_verifiers():
    try:
        urllib.request.urlopen("http://127.0.0.1:8090/v1/models", timeout=3)
        tags = json.loads(urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3).read())
    except OSError:
        pytest.skip("local SIE or Ollama server not running")

    models = {m["name"] for m in tags.get("models", [])}
    model = "qwen3.5:2b" if "qwen3.5:2b" in models else (next(iter(models), None))
    if not model:
        pytest.skip("no local Ollama model installed")

    daava = Daava(load_world(DATA), SIE(), use_rerank=False)
    res = run_agent_claim(
        daava,
        "Sharma Kirana Store claims 60 cases of Crunchy Bites 200g under SCH-KF-2026-11.",
        sender_phone="919800000101",
        received_on="2026-12-02",
        mode="local",
        model=model,
        save_trace=False,
    )
    assert res["spend_usd"] == 0.0
    assert res["verifier_failures"] == []
    # Agent either completes with verified PENDING_APPROVAL ₹1,200 or fails closed ON_HOLD
    assert res["status"] in {"PENDING_APPROVAL", "NEEDS_CLARIFICATION", "ON_HOLD"}
    if res["dossier"] is not None:
        assert Money(res["dossier"]["amount"]) == Money("1200")
