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
| DAAVA-030 | **Done** (acceptance: encode + score; out of order, on request) | 2026-11-30 | 2026-11-30 | **E**: `cd apps/daava && HF_HUB_OFFLINE=1 uv run python scripts/sie_smoke.py` against `./start_sie_local.sh` (offline, private cache, $0, `remote="forbid"`), Apple MPS. Results: `apps/daava/evals/results/sie_smoke_*.json`. **encode** `BAAI/bge-m3` OK: 1024-d, cold 18.3 s, warm 0.044 s (cosine Hinglish vs Devanagari of the same phrase 0.636, n=1, indicative only). **extract** `urchade/gliner_multi_pii-v1` OK: cold 9.5 s, warm 0.20 s, labelled spans with offsets. **score** `Qwen/Qwen3-Reranker-0.6B` first FAIL (partial cache), then OK after re-download (APPROVAL-C, user approved 2026-11-30, 1.1 GB into `.sie-local/hf-cache`): cold 11.7 s, warm 0.18 s, `served_by: local`. Scores are unbounded logits; sample "crunchy bites ka bada pack" put the 75 g pack 6.93 vs 200 g 6.90 (near-tie, n=1) → normalisation/abstention needed (DAAVA-035/050). **transcribe** `openai/whisper-large-v3-turbo` FAIL: model loads (7 s), but the pip `sie-server` lacks `sie-audio-prep` (not on PyPI; needs SIE Docker image/source build). Live tests: `uv run pytest -m live_local -q` → 3 passed. | Acceptance met (encode + score); extract also works; voice still blocked (APPROVAL-D). Cache audit: complete = bge-m3, arctic-embed-l-v2, whisper, gliner_multi_pii; incomplete = deberta zero-shot, e5-large (reranker now complete). REQ-01 now has three working SIE capabilities (encode, score, extract). Voice: use Kapso transcript path (DAAVA-041 fallback) unless audio-prep is obtained. |
| DAAVA-004 | **Done** | 2026-11-30 | 2026-11-30 | **E**: `./scripts/check.sh` → starter_kit 29 passed, daava 20 passed (3 live deselected), exit 0. Negative check: a temporary `assert 1 == 2` test made it print `FAIL daava tests: 1 failed…` and exit 1; after removing it, exit 0. | Runs both suites offline via `uv run`; prints one summary line per suite and the full output of failing suites to stderr. Secret scan is wired but skipped until `scripts/secret_scan.py` exists (DAAVA-005). Live SIE tests are never run by the gate. |
| DAAVA-005 | **Done** | 2026-12-01 | 2026-12-01 | **E**: `./scripts/check.sh` → starter_kit 29, daava 37 (17 new in `test_secret_scan.py`), secret scan 318 files / 0 findings, exit 0. A planted fake key in a newly staged file made the gate fail (1 finding); removed. | `scripts/secret_scan.py` (stdlib): scans git-tracked + staged files; rules for private-key blocks, AWS key IDs, `sk-` keys, Bearer tokens, `API=` lines, and high-entropy values assigned to key/secret/token/password names; ignores placeholders; prints `path:line: TYPE (value redacted, length N)` only. Allow-list: `research/_sources/*` (vendor docs) and the two Phase-3 fictional PII fixture files (keys generated from `random.Random(2026)`); inline `secret-scan: allow` for reviewed lines. Bug found and fixed during the build: an all-caps placeholder filter had hidden real-shaped AWS key IDs. Process note: one inspection command during the build printed two of the fictional fixture keys unmasked (random fakes, not credentials). |
| DAAVA-006 | **Done** | 2026-12-01 | 2026-12-01 | **E**: banner under the title of all 6 docs; 17 inline markers. Additions-only proven: every original line of each file survives as an in-order subsequence of the edited file (script in commit message context; 0 lines lost). `./scripts/check.sh` → 29 / 37 / 0 findings, exit 0. | Files: REQUIREMENTS_TRACEABILITY (status line), EVALUATION_PLAN (6 baseline numbers `[unmeasured]`), DEMO_SCRIPT ($0.03/claim), RISK_REGISTER (RSK-07 wrong path/default), PROJECT_DECISION (unsourced organizer quote, 0.10 margin, 0.88 confidence, competitors without URLs), ARCHITECTURE (PostgreSQL, OCR, reranker, 0.15 margin, GST, Next.js). Not done: a provenance line in `docs/competition/OFFICIAL_PROBLEM_STATEMENTS.md`; the source URL/date it was saved from is unknown to me, so the team should add it rather than me guessing. |
| DAAVA-007 … DAAVA-029, 031 … 080 | Not started | | | | |

## Requirement status snapshot

All REQ-01…REQ-13, README and D1–D6 are **Not started** (see REQUIREMENT_IMPLEMENTATION_MATRIX.md).
