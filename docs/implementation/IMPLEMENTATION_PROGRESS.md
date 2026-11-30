# Implementation progress

One row per task once it starts. Evidence levels:
- **E**: executed here; give the command.
- **D**: documentation only.
- **U**: untested.

A task is **Done** only when its DoD in TASK_BACKLOG.md holds and `scripts/check.sh` is green.

## Baseline (audit, 2026-11-30, commit `9d28fb4`)

| Item | State | Evidence |
|---|---|---|
| Overall | ~2% implemented (config + 5 tests) | CODEBASE_AUDIT.md |
| starter_kit tests | 29 passed | E: `cd starter_kit && uv run pytest -q` |
| Daava tests | 5 passed; `config.py` coverage 86% | E: `uv run --no-project --python 3.12 --with pytest --with pytest-cov python -m pytest apps/daava/backend/tests -q --cov=apps/daava/backend` |
| SIE local inference | none successful at audit time (all experiments BLOCKED 2026-11-19); first successes 2026-11-30, see DAAVA-030 | E: `research/pre_december_5/experiments/results/local_run.log` |
| Spend to date | $0 | E: run summaries `credits_debited_sum: 0` |
| Secrets in git | none | E: tree and history scans (SECURITY_AUDIT.md) |

Earlier plan tasks 1–3 (`docs/DAAVA_MASTER_IMPLEMENTATION_PLAN.md`) are done: repo setup, config, scaffold. Their content is covered by this backlog's baseline. DAAVA-001 *revises* the config.

## Task log

| Task | Status | Started | Finished | Evidence (level + command/result) | Notes |
|---|---|---|---|---|---|
| DAAVA-001 | **Done** | 2026-11-30 | 2026-11-30 | **E**: `uv run --no-project --python 3.12 --with pytest --with pytest-cov python -m pytest apps/daava/backend/tests -q --cov=apps.daava.backend.config` → 13 passed, config.py 99%; starter_kit 29 passed. Real `.env` now raises `ConfigError` (Serverless URL at budget 0), as intended. | Defaults: SIE `http://127.0.0.1:8090`, host `127.0.0.1`. `superlinked.txt` fallback removed. Settings now lazy (`get_settings()` / `config.SETTINGS`) so an unsafe env fails at startup, not at import. Local-host check uses parsed hostname (rejects `localhost.evil.com`). `ConfigError` subclasses `ValueError`. **User action:** set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. |
| DAAVA-002 | **Done** | 2026-11-30 | 2026-11-30 | **E**: `uv run --no-project --python 3.12 --with pytest python -m pytest apps/daava/backend/tests -q` → 17 passed (4 new in `test_env_example.py`); starter_kit 29 passed. `git check-ignore`: `.env` ignored, `.env.example` tracked. | `.gitignore` adds `!.env.example`. Daava example rewritten: local SIE, host 127.0.0.1, budget 0, all secrets empty; `DATABASE_URL` commented out (an empty value would blank the default). `starter_kit/.env.example` also tracked now (reviewed: no secret values). |
| DAAVA-003 | **Done** | 2026-11-30 | 2026-11-30 | **E**: `cd apps/daava && uv run pytest -q` → 20 passed (3 new in `test_project_setup.py`); same 20 from repo root; starter_kit 29 passed. `uv.lock` contains no openai/anthropic package. | `apps/daava/pyproject.toml` (Python 3.12): fastapi, uvicorn, pydantic, sie-sdk 0.11.1, pypdf, httpx, numpy; dev pytest. `starter_kit` is `package = false`, so the backlog fallback is used: pytest `pythonpath` adds the repo root and `starter_kit` (no install). `live_local` marker skipped by default. Runtime entry point (uvicorn) gets the same paths in DAAVA-064. |
| DAAVA-030 | **Partial** (done out of order, on request) | 2026-11-30 | — | **E**: `cd apps/daava && HF_HUB_OFFLINE=1 uv run python scripts/sie_smoke.py` against `./start_sie_local.sh` (offline, private cache, $0, `remote="forbid"`), Apple MPS. Results: `apps/daava/evals/results/sie_smoke_*.json`. **encode** `BAAI/bge-m3` OK: 1024-d, cold 18.3 s, warm 0.044 s (cosine Hinglish vs Devanagari of the same phrase 0.636, n=1, indicative only). **extract** `urchade/gliner_multi_pii-v1` OK: cold 9.5 s, warm 0.20 s, labelled spans with offsets. **score** `Qwen/Qwen3-Reranker-0.6B` FAIL: weights blob in cache is `*.incomplete` (interrupted download). **transcribe** `openai/whisper-large-v3-turbo` FAIL: model loads (7 s), but the pip `sie-server` lacks `sie-audio-prep` (not on PyPI; needs SIE Docker image/source build). Live tests: `uv run pytest -m live_local -q` → 2 passed. | Acceptance (encode + score) not met: score needs APPROVAL-C (re-download reranker ~1.2 GB). Cache audit: complete = bge-m3, arctic-embed-l-v2, whisper, gliner_multi_pii; incomplete = reranker-0.6B, deberta zero-shot, e5-large. REQ-01 now has two working SIE capabilities. Voice: use Kapso transcript path (DAAVA-041 fallback) unless audio-prep is obtained. |
| DAAVA-004 … DAAVA-029, 031 … 080 | Not started | | | | |

## Requirement status snapshot

All REQ-01…REQ-13, README and D1–D6 are **Not started** (see REQUIREMENT_IMPLEMENTATION_MATRIX.md).
