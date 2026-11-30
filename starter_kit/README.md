# Infer-a-Thon starter kit (problem-agnostic)

Built before the briefs (released 2026-12-05) so the 7 build days go to the problem, not plumbing.
It is **not** a project. It holds no candidate idea; the example agent is a fictional demo.

**Zero-spend by default.** The planner is a local open model (Ollama). SIE is the self-hosted server. Nothing calls a paid API unless you explicitly opt in. The Anthropic and SIE Serverless paths are kept only as off-by-default options.

```
Local LLM planner (Ollama, $0)     ──►  tools you write  ──►  SIE perception (embed/rerank/classify/extract/pii/asr)
        │                                     │                       │
        └──────── Trace (every step: ms, $, model, served_by, credits) ◄┘
                              │
             deterministic verifiers (checksums, arithmetic, citations, PII) → repair turn
                              │
                  demo UI (timeline)  ·  eval harness (ablations, per-language, p50/p95, $/item)
```

## Run

```bash
cd starter_kit
uv run pytest -q                                   # 29 offline tests (fake SIE, scripted/stubbed planner)
ollama serve &                                     # free local planner (brew install ollama)
uv run python -m examples.kb_agent "refund of 12 hazaar?"   # local LLM + local SIE, $0
KIT_PLANNER=scripted KIT_PERCEPTION=fake uv run python -m examples.kb_agent "refund of 12 hazaar?"
uv run uvicorn app.server:app --port 8000          # UI at http://127.0.0.1:8000
```

Free models (default):
- **Planner:** `KIT_PLANNER=local` uses Ollama at `127.0.0.1:11434`. `KIT_LOCAL_MODEL` defaults to `qwen3.5:2b`; `gemma4:e2b` and `gemma-4-e4b-it` are also on this Mac. All three support tool calling.
- **SIE:** start the self-hosted server from the repo root with `./start_sie_local.sh` (port 8090; `SIE_BASE_URL` defaults to it).

Paid (OFF; zero-spend policy, don't enable):
- `KIT_PLANNER=claude` needs the `paid-claude` extra and an Anthropic key, billed per token.
- SIE Serverless needs `SIE_API_KEY` and `SIE_BUDGET_USD` > 0. The kit refuses Serverless while the budget is 0, which is the default.

Copy `.env.example` to `.env`. Secrets are never printed.

## Modules

| File | Job |
|---|---|
| `kit/llm.py` | `LocalPlanner` (default, $0): tool loop against a local Ollama model that records every turn. `ScriptedPlanner` ($0): deterministic offline planner for tests and demo fallback. `ClaudePlanner`: paid, opt-in only. |
| `kit/agent.py` | `Agent(system, tools, planner, verifiers).run(task) -> Trace`. Failed verifiers trigger one repair turn. |
| `kit/tools.py` | `@reg.tool` turns a typed Python function into a validated tool (works with any planner). Errors go back to the model as `is_error`. |
| `kit/sie.py` | `P.embed / rerank / classify / extract / pii / transcribe`. Models are set in `MODELS` (swap there for ablations). There is a budget guard, and every call is logged into the trace. Backends: `sie` (local or Serverless) or `fake`. |
| `kit/retrieval.py` | `HybridIndex`: BM25, dense, RRF and rerank. Each stage can be switched off. Every hit says *why* it ranked. `cluster()` groups near-duplicates such as alerts, tickets or thread messages. |
| `kit/approvals.py` | `ApprovalGate`: request → approve/reject → execute; audited, no double execution. For any side-effecting action. |
| `kit/india.py` | Verifier layer: Aadhaar Verhoeff, GSTIN mod-36, PAN/IFSC/UPI/mobile checks, PII find/redact, `parse_amount` (lakh/crore/hazaar/Devanagari), `fmt_inr`, `resolve_date` (kal/parson/next Friday/DD-MM), `script_of`. |
| `kit/evals.py` | `run_eval`, `ablation`, `to_markdown`. Reports n, per-language results, p50/p95, $/item and a caveat, and saves JSON under `evals/results/`. |
| `kit/mocks.py` | `MockAPI` with failure and latency injection, `with_retries`, and Kapso helpers (`verify_signature`, `parse_webhook`, `Deduper`, `fake_kapso_event`). |
| `app/` | FastAPI: `/api/run`, `/api/runs`, `/webhooks/kapso` (HMAC + dedupe), and a single-file trace UI. |

## Honest status (2026-11-19)
- Offline tests: 29/29 pass. This is evidence level **E** for the deterministic parts and wiring only.
- Local planner, **live, $0**: `qwen3.5:2b` ran the demo end to end (search → answer → both verifiers passed, ~8 s, 1 run). A 2B model sometimes skips optional tools (here `redact_pii` and `parse_amount`), so keep the important checks in deterministic verifiers, not in the prompt. 1 run proves the wiring, not the quality.
- Claude planner: paid; not used. No call has ever succeeded (the env key returned 401), so $0 was spent.
- SIE perception against the local server: see `research/pre_december_5/02_SIE_EXPERIMENT_RESULTS.md`.
- `classify` uses `GLiNER2.5-Decide`, which is Serverless-only. Locally it falls back to the deberta zero-shot NLI model.

On Dec 5, read **`PLUG_IN_THE_PS.md`**.
