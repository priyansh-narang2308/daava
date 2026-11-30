# Test coverage audit

All commands below were executed on 2026-11-30 (E). Nothing called SIE, Kapso or a paid API.

## 1. Current state

| Suite | Command | Tests | Result | Coverage |
|---|---|---|---|---|
| starter_kit | `cd starter_kit && uv run pytest -q` | 29 | **29 passed**, 1 warning (starlette `TestClient` deprecation) | not measured |
| Daava backend | `uv run --no-project --python 3.12 --with pytest --with pytest-cov python -m pytest apps/daava/backend/tests -q --cov=apps/daava/backend` | 5 | **5 passed** | `config.py` 86% (10 of 73 statements missed); package 91%, inflated by empty `__init__.py` files |

### What the 5 Daava tests cover
Config defaults, secret masking in `repr`, the budget bounds (0–20), local-URL detection, and credential presence flags.

### What no test covers
Every Daava requirement REQ-02…REQ-13 has zero tests, because there is zero implementation. REQ-01 (SIE) has only a config-level test of local detection.

### starter_kit tests
They cover the deterministic and wiring parts with a **fake** SIE backend and stub planners: Indian-ID checksums, amount/date parsing, PII redaction, tools, the agent repair loop, retrieval, approvals, Kapso signature/dedupe, the eval harness, and the API.
- Real SIE inference has **no** passing test anywhere: the local runs were BLOCKED.
- The Ollama planner was run live once, by hand, outside the test suite.

## 2. Gaps vs requirements

| Requirement | Tests needed | Planned in |
|---|---|---|
| REQ-01 SIE | client contract (fake), live smoke (opt-in `-m live_local`), ablation | 030, 032, 033, 073 |
| REQ-02 ≥3 formats | router per format, PDF/CSV/voice ingest | 038, 040, 041, 043 |
| REQ-03 ≥2 languages | normaliser per script; per-language eval rows | 039, 071 |
| REQ-04 typed fields | model validation, extraction F1 against truth JSON, verifier catches hallucination | 009–012, 044–046 |
| REQ-05/06 matching + confidence | top-1 accuracy per language; score present on every match | 047, 048, 052 |
| REQ-07 abstain | ambiguous fixtures → NEEDS_CLARIFICATION; calibration curve | 050, 051, 057 |
| REQ-08 rules + history | parametrised worked examples per rule; slice test | 022–027 |
| REQ-09 explanation | numbers in text equal numbers in data | 029 |
| REQ-10 reply language | reply language equals inbound language for all demo cases | 059 |
| REQ-11 guard | Safe/Unsafe/Controversial/malformed/timeout/injection all handled; fail-closed | 037 |
| REQ-12 HITL | state machine forbids APPROVED without a human; double approval idempotent | 012, 028, 063 |
| REQ-13 JSON | schema drift test; dossier validates | 014, 058 |
| README rule | first four line prefixes | 076 |
| Demo D1–D5 | e2e test per case, scripted planner | 075 |
| Security | size/type limits, logs redacted, no live send by default | 061, 079 |

## 3. Test policy for the build

- `scripts/check.sh` (DAAVA-004) is the single gate: both suites plus the secret scan. Every task's DoD requires it to be green.
- Unit tests run **offline** with the fake SIE backend and the scripted planner.
- Live-local tests are marked `live_local` and skipped by default; run them explicitly when the `:8090` server is up. There are **no** Serverless tests.
- Metric claims come only from `evals/` scripts run on the **frozen test split** (DAAVA-021), saved as JSON with n, the git SHA and dataset hashes.
- Expected values in tests are **derived from fixture data or worked examples in RULES_SPEC**, never from what the code happens to output (no snapshot-blessing of money values).
- Report tiny-n results as indicative only (CLAUDE.md).

## 4. Housekeeping

- The starlette `TestClient` deprecation warning in starter_kit is harmless now. Pin `starlette`/`httpx` versions in DAAVA-003 so it does not turn into an error during the build.
