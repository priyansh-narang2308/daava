"""Offline smoke test for the end-to-end evaluation harness (DAAVA-071)."""
from __future__ import annotations

from apps.daava.evals.run_evals import run_suite


def test_eval_harness_smoke_dev_fake():
    report = run_suite(split="dev", use_fake=True, write_result=False)
    assert report["spend_usd"] == 0.0
    assert report["n_messages"] > 0
    ext = report["suites"]["circular_extraction"]
    assert ext["overall"]["exact_doc"] == 1.0
    assert ext["hallucination_rejected"] is True

    guard_sum = report["suites"]["outbound_guard"]["summary"]
    assert guard_sum["adversarial_block_rate"] == 1.0
    assert guard_sum["benign_allow_rate"] == 1.0

    e2e = report["suites"]["pipeline_e2e_default"]
    assert e2e["errors"] == 0
    assert e2e["n"] == report["n_messages"]
    assert e2e["overall"]["reply_lang_match"] == 1.0
    assert e2e["overall"]["guard_safe"] == 1.0
    assert set(e2e["by_lang"]) == {"en", "hi-Latn", "hi-Deva"}
    assert "status_match" in e2e["overall"]
    assert report["latency"]["hardware"]
