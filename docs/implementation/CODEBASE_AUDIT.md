# Codebase audit: Daava

- **Audited:** 2026-11-30, branch `main`, commit `9d28fb4` (clean tree), 291 tracked files.
- **Method:** I read every first-party source file, ran both test suites, ran a secret scan over the tree and the git history, and checked local services. I treated earlier documents as claims to verify, not as facts.
- **Evidence levels:** E = executed here; D = documentation only; U = untested.

## 1. Headline

Daava is about **2% implemented**. The only working code is a settings loader (`apps/daava/backend/config.py`, 139 lines) and its 5 tests.

Everything else is still to be built:
- models, rules, SIE client, ingestion, matching, agent, API
- Kapso, guard, UI, data and evals

The `__init__.py` files in those packages contain only docstrings.

The reusable asset is `starter_kit/`, a tested agent kit with 29 offline tests passing:
- local planner
- SIE wrapper
- hybrid retrieval
- Indian-ID verifiers
- approval gate
- Kapso mocks
- eval harness
- trace UI

Most of the backlog wraps or extends it rather than rewriting it.

## 2. Repository map (tracked)

| Area | Files | What it is | Status |
|---|---|---|---|
| `apps/daava/backend/` | 12 | `config.py`, `tests/test_config.py`, 9 empty packages (`api`, `engine`, `ingestion`, `models`, `rules`, `sie`, `tests`) | config only (E) |
| `apps/daava/data/` | 1 | README with the synthetic-data policy; `catalogs/ circulars/ ledgers/ evidence/ audio/` are empty | no data |
| `apps/daava/frontend/` | 0 | `src/` is empty | not started |
| `starter_kit/` | ~22 | `kit/` (12 modules), `app/` (FastAPI + single-file UI), `examples/kb_agent.py`, `tests/test_kit.py` | 29/29 tests (E) |
| `docs/` | 11 | decision, architecture, traceability, risk, demo, eval, master plan, strategy, dossier, handoff, official PS | planning only; contains overclaims (see MARKDOWN audit) |
| `research/` | ~240 | iteration 1–2, Phase 3, Superlinked notes, saved vendor docs | reference; iteration 1/2 must not be modified |
| root | 4 | `CLAUDE.md`, `.gitignore`, `start_sie_local.sh`, research notes | — |

Not tracked (ignored): `apps/daava/backend/.env` (real keys, see SECURITY_AUDIT), `.sie-local/` (22 GB model cache), `.venv/`, caches.

## 3. Test results (executed 2026-11-30)

| Suite | Command | Result | Coverage |
|---|---|---|---|
| starter_kit | `cd starter_kit && uv run pytest -q` | **29 passed**, 1 deprecation warning (starlette TestClient) | not measured |
| Daava backend | `uv run --no-project --python 3.12 --with pytest python -m pytest apps/daava/backend/tests -q` | **5 passed** | `config.py` 86%; package total 91% (empty packages count as covered) |

These tests prove the config loader and the kit's deterministic and wiring parts. **No test exercises any Daava business behaviour, because none exists yet.**

## 4. File-by-file: Daava backend

### `config.py` (E)
Works as written: a frozen `Settings` object, secrets marked `repr=False`, and a budget guard (0 ≤ budget ≤ 20).

| # | Finding | Severity | Task |
|---|---|---|---|
| C1 | `sie_base_url` defaults to `https://api.superlinked.com` (Serverless, paid). It contradicts the zero-spend rule and the local server on `:8090`. The real `.env` also sets the Serverless URL. Spend is blocked today only because `SIE_BUDGET_USD=0` **and** nothing calls SIE yet. | High | DAAVA-001 |
| C2 | `_load_superlinked_fallback()` reads `API=` lines from a plaintext `superlinked.txt` at the repo root into `SIE_API_KEY`. It is a hidden credential path; the file is ignored but absent. | Medium | DAAVA-001 |
| C3 | `host` defaults to `0.0.0.0` (all interfaces). | Medium | DAAVA-001 |
| C4 | No validation links the base URL to the budget, so a Serverless URL with budget 0 is accepted silently. | Medium | DAAVA-001 |
| C5 | `.env.example` is untracked: the `.gitignore` pattern `.env.*` swallows it. | Low | DAAVA-002 |

### `tests/test_config.py` (E)
Five meaningful tests. They import `apps.daava.backend.config`, which works from the repo root because of the `apps/__init__.py` namespace. There is no project file (`pyproject.toml`), so how to run the tests is undocumented (DAAVA-003).

### Empty packages
`api`, `engine`, `ingestion`, `models`, `rules`, `sie`: docstring only. Their names match the backlog, so they are kept.

## 5. starter_kit reuse map (verified by reading code + 29 tests)

| Module | Provides | Daava use | Task |
|---|---|---|---|
| `kit/india.py` | Verhoeff/Aadhaar, GSTIN mod-36, PAN/IFSC/UPI/mobile checks; PII find/redact; `parse_amount` (lakh/crore/hazaar/Devanagari); `fmt_inr`; `resolve_date` (kal/parson/DD-MM); `script_of` | money parsing, dates, language tag, GSTIN validation, log redaction | 009, 011, 039, 065, 079 |
| `kit/sie.py` | `P.embed/rerank/classify/extract/pii/transcribe`, `MODELS` map, budget guard, per-call trace, `fake` backend | wrapped by the Daava SIE client | 032 |
| `kit/retrieval.py` | `HybridIndex` (BM25, dense, RRF, rerank, explain-why), `cluster()` | catalogue index | 034, 035 |
| `kit/llm.py` | `LocalPlanner` (Ollama, $0), `ScriptedPlanner`, `ClaudePlanner` (paid, opt-in; **never enable**) | planner | 054 |
| `kit/agent.py` | `Agent(...).run() -> Trace` with verifiers + one repair turn | agent loop | 053–055 |
| `kit/tools.py` | `@reg.tool` typed tools, errors returned as `is_error` | tools | 053 |
| `kit/approvals.py` | `ApprovalGate`: audited request → approve/reject → execute, with no double execution | HITL | 063 |
| `kit/mocks.py` | `MockAPI` (failure/latency injection), `with_retries`, Kapso `verify_signature`, `parse_webhook`, `Deduper`, `fake_kapso_event` | webhook receiver, sender mock | 060–062 |
| `kit/evals.py` | `run_eval`, `ablation`, `to_markdown` (n, per-language, p50/p95, $/item, caveat) | eval harness | 071–073 |
| `kit/telemetry.py` | `Trace` | trace export | 065 |
| `app/static/index.html` | single-file trace timeline UI | UI base | 066, 069 |

Caveats:
- `kit` was built and tested against the **fake** SIE backend. Its real-SIE paths are unverified (U) because the local server never served a model successfully (§6).
- `classify` defaults to `GLiNER2.5-Decide`, which is Serverless-only, and falls back to deberta locally.

## 6. SIE readiness (E: measured failures)

- The local runs on 2026-11-19 (`research/pre_december_5/experiments/results/`, runs `125934` and `224322`) ended **BLOCKED** for every experiment (PRE, R1, R2, X1–X10). Causes: network errors during Hugging Face downloads, and 900-second model-load timeouts (whisper, gliner PII).
- **No SIE model has produced a successful inference in this repository.** Spend was $0 (credits_debited_sum = 0).
- Cached locally (22 GB, `.sie-local/hf-cache`): bge-m3, Qwen3-Reranker-0.6B, deberta-v3-large-zeroshot, whisper-large-v3-turbo, gliner_multi_pii-v1, snowflake-arctic-embed-l-v2, multilingual-e5-large, mdeberta-v3-base.
  - Missing: `fastino/gliner2-large-v1` (extraction).
- Serverless-only (paid, so not available under zero spend): GLiNER2.5-Decide, Hy-MT2, GLM-OCR, Qwen3Guard.
- SIE server on `:8090` is **not running** now. Ollama on `:11434` **is** running. It lists `qwen3.5:2b`, `gemma4:e2b`, `all-minilm`, `nomic-embed-text` and an unrelated `gst-audit-a4`; `gemma-4-e4b-it` (named in the docs) is not listed.

Consequence: REQ-01 ("Use Superlinked SIE") is the top delivery risk. DAAVA-030 is a Day-1 P0 blocker.

## 7. What the docs claim vs what exists

| Claimed (docs) | Reality |
|---|---|
| `starter_kit/sie.py`, `starter_kit/agent.py`, `starter_kit/config.py` | Paths are `starter_kit/kit/*.py`; there is no `starter_kit/config.py`, it is `kit/config.py` |
| `apps/daava/backend/sie_inference/`, `normalizer.py`, `abstention.py`, `engine.py`, `explainer.py`, `responder.py`, `guard.py` | none exist |
| `test_sie.py`, `test_multimodal_ingestion.py`, `test_messy_catalog_matching.py`, `test_abstention_on_ambiguous_sku.py`, `test_outbound_guardrail.py` | none exist |
| Next.js frontend | empty folder |
| PostgreSQL (ARCHITECTURE) / SQLite (plan) | no database code |
| `SIE_BUDGET_USD=20` default (RISK_REGISTER) | default is 0 |

## 8. Recommendations (all are tasks in the backlog)

1. Fix the config defaults before anything calls SIE (001).
2. Make local SIE serve at least encode and score, and record E-level evidence (030).
3. Build the Day-1 deterministic slice: circular + ledger + invoice → rules → entitlement → evidence dossier. It needs no model at all (009–012, 016–018, 022–023, 027, 029, 040, 043, 058).
4. Reuse `kit/*` rather than re-implementing.
5. Resolve the four user decisions in RISK_AND_BLOCKER_REGISTER.md (zero spend vs free credits, guard model, demo numbers, UI stack).
