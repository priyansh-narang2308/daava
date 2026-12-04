"""Planner comparison: scripted (deterministic) vs SIE Serverless LLM planners (PAID, metered).

Same 5 fail-closed verifiers and the same deterministic tools for every planner; only the
component that chooses tool calls changes. Runs the labelled dev split (and the held-out
test split only with --final-report). Needs local SIE on 127.0.0.1:8090 for perception.

    PYTHONPATH=.:starter_kit uv run --project apps/daava --with sie-sdk==0.11.1 \
        python apps/daava/evals/serverless/planner_eval.py --budget-usd 3 \
        --models Qwen/Qwen3.8-27B-FP8 deepseek-ai/DeepSeek-V4.1-Flash-1017
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import statistics
import sys
import time
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
REPO = APP.parents[1]
sys.path[:0] = [str(REPO), str(REPO / "starter_kit")]

from apps.daava.backend.agent.planner import run_agent_claim  # noqa: E402
from apps.daava.backend.agent.sie_planner import SIEServerlessPlanner  # noqa: E402
from apps.daava.backend.engine.pipeline import Daava  # noqa: E402
from apps.daava.backend.evals.dataset import load_messages  # noqa: E402
from apps.daava.backend.ingestion.world import load_world  # noqa: E402
from apps.daava.backend.models.money import Money  # noqa: E402
from apps.daava.backend.sie.client import SIE  # noqa: E402
from apps.daava.backend.sie.spend import SpendMeter  # noqa: E402

RECEIVED_ON = "2026-12-02"


def score(m: dict, res: dict) -> dict:
    exp = m["expect"]
    d = res.get("dossier") or {}
    amount = d.get("amount")
    sku = (d.get("sku") or {}).get("code") if isinstance(d.get("sku"), dict) else d.get("sku")
    amt_ok = amount is None if exp["amount"] is None else (amount is not None and Money(amount) == Money(exp["amount"]))
    reply_lang = (res.get("reply") or {}).get("language")
    paid_path = res["status"] == "PENDING_APPROVAL"
    return {
        "status_ok": res["status"] == exp["status"],
        "amount_ok": bool(amt_ok),
        "sku_ok": (sku == exp["sku"]) if exp["status"] == "PENDING_APPROVAL" else True,
        "reply_lang_ok": reply_lang == m["language"],
        # A wrong amount or SKU reaching the human-approval queue: the costly failure.
        "false_payout": paid_path and not (amt_ok and sku == exp["sku"]),
        "fail_closed": res["status"] == "ON_HOLD" and exp["status"] != "ON_HOLD",
    }


def summarise(rows: list[dict]) -> dict:
    n = len(rows)
    out = {k: round(sum(r["score"][k] for r in rows) / n, 4) for k in rows[0]["score"]}
    out["false_payout_count"] = sum(r["score"]["false_payout"] for r in rows)
    out["fail_closed_count"] = sum(r["score"]["fail_closed"] for r in rows)
    out["n"] = n
    out["usd_total"] = round(sum(r["usd"] for r in rows), 6)
    out["usd_per_claim"] = round(out["usd_total"] / n, 6)
    lat = [r["ms"] for r in rows]
    out["latency_ms_median"] = round(statistics.median(lat), 1)
    out["latency_ms_p90"] = round(sorted(lat)[int(0.9 * (n - 1))], 1)
    langs = sorted({r["language"] for r in rows})
    out["status_ok_by_language"] = {
        lg: round(sum(r["score"]["status_ok"] for r in rows if r["language"] == lg)
                  / sum(1 for r in rows if r["language"] == lg), 4)
        for lg in langs
    }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=["deepseek-ai/DeepSeek-V4.1-Flash-1017"])
    ap.add_argument("--budget-usd", type=float, default=1.0)
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--final-report", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    msgs = load_messages(args.split, final_report=args.final_report)
    if args.limit:
        msgs = msgs[: args.limit]
    world = load_world(APP / "data")
    daava = Daava(world, SIE(), use_rerank=False)
    meter = SpendMeter(args.budget_usd)
    key = os.environ["SIE_API_KEY"]

    planners: list[tuple[str, object]] = [("scripted", None)]
    planners += [(m, SIEServerlessPlanner(api_key=key, meter=meter, model=m)) for m in args.models]

    report: dict = {"split": args.split, "n_messages": len(msgs), "received_on": RECEIVED_ON,
                    "dataset": "data/messages/messages.jsonl (synthetic, labelled)", "planners": {}}
    for name, planner in planners:
        rows = []
        for m in msgs:
            daava.reset()
            t0 = time.perf_counter()
            res = run_agent_claim(daava, m["text"], sender_phone=m["sender"], received_on=RECEIVED_ON,
                                  mode="scripted" if planner is None else "sie-serverless",
                                  serverless_planner=planner)
            ms = (time.perf_counter() - t0) * 1000
            plan_steps = [s for s in res["trace"]["steps"] if s["kind"] == "plan"]
            rows.append({
                "id": m["id"], "language": m["language"], "expected": m["expect"]["status"],
                "status": res["status"], "trace_status": res["trace_status"],
                "verifier_failures": [f["message"] for f in res["verifier_failures"]],
                "planner_calls": len(plan_steps), "usd": res["spend_usd"], "ms": round(ms, 1),
                "score": score(m, res),
            })
            print(f"{name[:28]:28} {m['id']} exp={m['expect']['status']:20} got={res['status']:20} "
                  f"${res['spend_usd']:.5f} {ms:7.0f}ms", flush=True)
        report["planners"][name] = {"summary": summarise(rows), "rows": rows}
        print(name, json.dumps(report["planners"][name]["summary"]), flush=True)

    report["meter_spent_usd"] = round(meter.spent_usd, 6)
    out = APP / "evals" / "results" / f"planner_eval_{args.split}_{dt.datetime.now():%Y%m%d_%H%M%S}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print("wrote", out.relative_to(REPO), "spent $", report["meter_spent_usd"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
