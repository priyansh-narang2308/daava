# Daava task backlog (DAAVA-001 … DAAVA-080)

Generated 2026-11-30 from one task table (`docs/implementation/tools/gen_backlog.py`; edit the table there and re-run). Audit baseline: commit `9d28fb4`.

Legend: Priority P0 = critical for a valid submission, P1 = strongly needed, P2 = optional. MoSCoW in the summary table. Effort is focused engineering hours for one person. Requirement IDs follow `docs/REQUIREMENTS_TRACEABILITY.md` (REQ-01…REQ-13) and demo bullets D1–D6 (see REQUIREMENT_IMPLEMENTATION_MATRIX.md).

**Zero-spend constraint applies to every task** (CLAUDE.md, user rule 2026-11-19): local SIE on 127.0.0.1:8090, Ollama planner, no Anthropic/OpenAI/Serverless calls, no live WhatsApp sends.

**Standard definition of done (applies to every task):** Acceptance criteria met; listed tests added and `scripts/check.sh` green; no paid call, live send or secret in output; IMPLEMENTATION_PROGRESS.md updated with evidence level (E/D/U) and the command that proves it; NEXT_TASK.md advanced.

## Summary

| ID | Title | Pri | MoSCoW | Workstream | Day | h | Depends on | Req |
|---|---|---|---|---|---|---|---|---|
| DAAVA-001 | Make config zero-spend and local by default | P0 | Must | Security/Config | 1 | 1.5 | — | REQ-01 |
| DAAVA-002 | Track a safe `.env.example` | P0 | Must | Security/Config | 1 | 0.5 | 001 | — |
| DAAVA-003 | Create the Daava Python project | P0 | Must | Infrastructure | 1 | 1.5 | 001 | REQ-01 |
| DAAVA-004 | One-command check script | P0 | Must | Infrastructure | 1 | 0.5 | 003 | — |
| DAAVA-005 | Secret scanner for the working tree | P0 | Must | Security/Config | 1 | 1 | 004 | — |
| DAAVA-006 | Mark overclaims and fabricated numbers in existing docs | P0 | Must | Documentation | 1 | 1.5 | — | All |
| DAAVA-007 | Freeze one canonical set of five demo cases | P0 | Must | Demo | 1 | 1.5 | 006 | D1–D5 |
| DAAVA-008 | Write the scheme rules specification | P0 | Must | Financial Engine | 1 | 2 | 007 | REQ-08, REQ-09 |
| DAAVA-009 | Money and quantity value types | P0 | Must | Domain Model | 1 | 1 | 003 | REQ-04 |
| DAAVA-010 | Scheme model | P0 | Must | Domain Model | 1 | 1 | 009 | REQ-04 |
| DAAVA-011 | ERP master and ledger models | P0 | Must | Domain Model | 1 | 1 | 009 | REQ-04 |
| DAAVA-012 | Claim, evidence and status state machine | P0 | Must | Domain Model | 1 | 1.5 | 010, 011 | REQ-04, REQ-12, REQ-13 |
| DAAVA-013 | Inbound and outbound message models | P0 | Must | Domain Model | 2 | 1 | 009 | REQ-02, REQ-06, REQ-07 |
| DAAVA-014 | Export JSON Schemas for the dossier and outbound payload | P0 | Must | Domain Model | 1 | 0.5 | 012 | REQ-13 |
| DAAVA-015 | SQLite store with append-only audit log | P0 | Must | Persistence | 2 | 2 | 012, 013 | REQ-08, REQ-12 |
| DAAVA-016 | Synthetic SKU catalogue with multilingual aliases | P0 | Must | Synthetic Data | 1 | 2 | 011 | REQ-05 |
| DAAVA-017 | Synthetic scheme circulars (PDF) with ground truth | P0 | Must | Synthetic Data | 1 | 2 | 010, 016 | REQ-02, REQ-04 |
| DAAVA-018 | Synthetic ERP ledger and invoices with traps | P0 | Must | Synthetic Data | 1 | 2 | 011, 016, 017 | REQ-02, REQ-08 |
| DAAVA-019 | Synthetic WhatsApp text messages (EN / Hinglish / Devanagari) | P0 | Must | Synthetic Data | 2 | 2 | 016, 017 | REQ-02, REQ-03 |
| DAAVA-020 | Voice-note fixtures | P1 | Must | Synthetic Data | 4 | 2 | 019 | REQ-02, REQ-03 |
| DAAVA-021 | Dataset manifest and held-out split | P0 | Must | Evaluation | 2 | 1 | 016, 017, 018, 019 | All |
| DAAVA-022 | Rule R-101: scheme validity window | P0 | Must | Financial Engine | 1 | 1 | 008, 012 | REQ-08 |
| DAAVA-023 | Rule R-102: slab entitlement computation | P0 | Must | Financial Engine | 1 | 1.5 | 008, 012 | REQ-08 |
| DAAVA-024 | Rule R-103: duplicate claim detection | P0 | Must | Financial Engine | 3 | 1 | 015, 022 | REQ-08 |
| DAAVA-025 | Rule R-104: SKU / region / party eligibility | P0 | Must | Financial Engine | 3 | 1 | 022 | REQ-08 |
| DAAVA-026 | Rule R-105: ledger reconciliation | P0 | Must | Financial Engine | 3 | 1.5 | 024 | REQ-08 |
| DAAVA-027 | Entitlement calculator (rule orchestration) | P0 | Must | Financial Engine | 1 | 1.5 | 022, 023 | REQ-08, REQ-09 |
| DAAVA-028 | Rule R-106: human-approval policy | P0 | Must | HITL | 3 | 1 | 027 | REQ-12 |
| DAAVA-029 | Deterministic explanation builder | P0 | Must | Financial Engine | 1 | 1.5 | 027 | REQ-09 |
| DAAVA-030 | Bring local SIE up with cached models and record a smoke result | P0 | Must | SIE | 1 | 3 | — | REQ-01 |
| DAAVA-031 | Obtain a local extraction model | P1 | Must | SIE | 2 | 1 | 030 | REQ-01, REQ-04 |
| DAAVA-032 | Daava SIE client wrapper | P0 | Must | SIE | 2 | 2 | 003, 030 | REQ-01 |
| DAAVA-033 | SIE contract tests (fake + opt-in live) | P0 | Must | SIE | 2 | 1 | 032 | REQ-01 |
| DAAVA-034 | Catalogue index: BM25 + bge-m3 dense (RRF) | P0 | Must | Matching | 2 | 2 | 016, 032 | REQ-05 |
| DAAVA-035 | Reranker stage (Qwen3-Reranker-0.6B) and score normalisation | P1 | Should | Matching | 2 | 1.5 | 034 | REQ-05, REQ-06 |
| DAAVA-036 | Decide the guard model under zero spend (DECISION-02) | P0 | Must | Messaging/Guard | 1 | 1 | — | REQ-11 |
| DAAVA-037 | Outbound guard (fail-closed) | P0 | Must | Messaging/Guard | 4 | 2.5 | 013, 036 | REQ-11 |
| DAAVA-038 | Ingestion router | P0 | Must | Ingestion | 2 | 1 | 013 | REQ-02 |
| DAAVA-039 | Text normaliser: script, numbers, dates | P0 | Must | Ingestion | 2 | 1.5 | 038 | REQ-03, REQ-04 |
| DAAVA-040 | PDF ingestion with page and span evidence | P0 | Must | Ingestion | 1 | 1.5 | 012 | REQ-02 |
| DAAVA-041 | Voice ingestion via local SIE Whisper | P1 | Must | Ingestion | 4 | 2 | 020, 032, 038 | REQ-02, REQ-03 |
| DAAVA-042 | Photo / scanned-document ingestion | P2 | Could | Ingestion | 5 | 2 | 038 | REQ-02 |
| DAAVA-043 | ERP / ledger CSV ingestion | P0 | Must | Ingestion | 1 | 1 | 011 | REQ-02 |
| DAAVA-044 | Scheme-circular field extraction | P0 | Must | Extraction | 2 | 3 | 017, 031, 032, 040 | REQ-04 |
| DAAVA-045 | Claim-message field extraction | P0 | Must | Extraction | 2 | 2.5 | 019, 032, 039 | REQ-04 |
| DAAVA-046 | Extraction verifier | P0 | Must | Extraction | 2 | 1 | 044, 045 | REQ-04 |
| DAAVA-047 | SKU matcher with confidence | P0 | Must | Matching | 2 | 2 | 034, 045 | REQ-05, REQ-06 |
| DAAVA-048 | Party / retailer matcher | P1 | Must | Matching | 3 | 1.5 | 034 | REQ-05, REQ-06 |
| DAAVA-049 | Scheme resolver | P1 | Must | Matching | 3 | 1 | 044, 047 | REQ-05 |
| DAAVA-050 | Abstention policy | P0 | Must | Matching | 3 | 1.5 | 047 | REQ-07 |
| DAAVA-051 | Calibrate thresholds on the dev split | P1 | Should | Evaluation | 3 | 1.5 | 021, 050 | REQ-06, REQ-07 |
| DAAVA-052 | Matching baseline vs model ablation | P1 | Must | Evaluation | 6 | 1.5 | 035, 047, 071 | REQ-01, REQ-05 |
| DAAVA-053 | Register Daava tools | P0 | Must | Agent | 3 | 2 | 027, 044, 045, 047, 050 | REQ-05, REQ-08 |
| DAAVA-054 | Planner: local Ollama + scripted fallback | P0 | Must | Agent | 3 | 2 | 053 | — |
| DAAVA-055 | Agent verifiers | P0 | Must | Agent | 3 | 1.5 | 053 | REQ-04, REQ-08, REQ-10, REQ-12 |
| DAAVA-056 | Claim pipeline orchestration | P0 | Must | Agent | 3 | 2.5 | 015, 028, 029, 054, 055 | REQ-02…REQ-13 |
| DAAVA-057 | Clarification loop | P1 | Must | Agent | 4 | 2 | 050, 056, 059 | REQ-07, REQ-10 |
| DAAVA-058 | Claim dossier builder | P0 | Must | Financial Engine | 1 | 1.5 | 014, 027, 029 | REQ-13 |
| DAAVA-059 | Reply in the sender's language | P0 | Must | Messaging/Guard | 4 | 2 | 013, 029 | REQ-06, REQ-10 |
| DAAVA-060 | Kapso webhook receiver (mock-first) | P1 | Should | Messaging/Kapso | 4 | 1.5 | 038, 064 | REQ-02 |
| DAAVA-061 | Outbound sender with dry-run default | P1 | Should | Messaging/Kapso | 4 | 1.5 | 037, 063 | REQ-10, REQ-11, REQ-12 |
| DAAVA-062 | Kapso media handling (mock) | P2 | Could | Messaging/Kapso | 5 | 1 | 041, 060 | REQ-02 |
| DAAVA-063 | Approval gate integration | P0 | Must | HITL | 3 | 1.5 | 015, 028 | REQ-12 |
| DAAVA-064 | FastAPI application | P0 | Must | API | 4 | 2 | 056, 063 | REQ-13 |
| DAAVA-065 | Trace and audit export | P1 | Must | Observability | 4 | 1 | 015, 056 | REQ-09, REQ-13 |
| DAAVA-066 | Decide UI stack (DECISION-04) | P1 | Must | Frontend | 1 | 0.5 | — | — |
| DAAVA-067 | Claims inbox and dossier view | P1 | Must | Frontend | 5 | 3 | 064, 066 | REQ-06, REQ-09, REQ-13 |
| DAAVA-068 | Approval console | P1 | Must | Frontend | 5 | 1.5 | 063, 067 | REQ-12 |
| DAAVA-069 | Trace timeline view | P2 | Should | Frontend | 5 | 1.5 | 065, 067 | REQ-01, REQ-09 |
| DAAVA-070 | Demo control panel and reset | P1 | Should | Demo | 5 | 1.5 | 064 | — |
| DAAVA-071 | Evaluation harness | P0 | Must | Evaluation | 6 | 2 | 021, 056 | All |
| DAAVA-072 | Run end-to-end evaluation and record results | P0 | Must | Evaluation | 6 | 1.5 | 071 | All |
| DAAVA-073 | Ablation report: with vs without each SIE model | P1 | Must | Evaluation | 6 | 1 | 052, 072 | REQ-01 |
| DAAVA-074 | Latency and cold-start measurement | P2 | Should | Evaluation | 6 | 1 | 072 | — |
| DAAVA-075 | Five demo-case fixtures and end-to-end tests | P0 | Must | Demo | 6 | 2 | 007, 056, 057, 059, 063 | D1–D5 |
| DAAVA-076 | README with the mandatory four lines | P0 | Must | Documentation | 7 | 2 | 072, 075 | README rule |
| DAAVA-077 | "What already exists" competitor statement | P1 | Must | Documentation | 7 | 1 | 076 | D6 |
| DAAVA-078 | Recorded demo fallback | P0 | Must | Demo | 7 | 1.5 | 070, 075 | D1–D6 |
| DAAVA-079 | Security hardening pass | P0 | Must | Security/Config | 5 | 2 | 060, 061, 064 | — |
| DAAVA-080 | Submission verification | P0 | Must | Submission | 7 | 2 | 072, 076, 077, 078, 079 | All |

Total estimated effort: **124 h** (~18 h/day across the team for 7 days).

## DAAVA-001 — Make config zero-spend and local by default

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Security/Config · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** Defaults that cannot spend money or expose the server.
- **Current state (verified 2026-11-30):** Default `SIE_BASE_URL` is the paid Serverless endpoint; `host` defaults to 0.0.0.0; `_load_superlinked_fallback()` reads an API key from a plaintext `superlinked.txt` at repo root.
- **Required change:** Default SIE URL -> `http://127.0.0.1:8090`; default host -> `127.0.0.1`; delete the `superlinked.txt` fallback; refuse a non-local SIE URL while `SIE_BUDGET_USD == 0`.
- **Files / modules:** `apps/daava/backend/config.py, apps/daava/backend/tests/test_config.py`
- **Dependencies:** none · **Unblocks:** DAAVA-002, DAAVA-003
- **Implementation instructions:** Change the defaults in `Settings`. Remove `_load_superlinked_fallback` and its call. Add a `validate()` that raises `ConfigError` when `not is_sie_local and sie_budget_usd == 0`. Keep `repr=False` on secrets.
- **Acceptance criteria:** Fresh env with no variables -> local URL, 127.0.0.1, `is_zero_spend` True. Serverless URL + budget 0 -> `ConfigError`. No code path reads `superlinked.txt`.
- **Tests required:** Update `test_config_defaults`; add `test_serverless_refused_at_zero_budget`, `test_no_plaintext_key_fallback` (grep the module source).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low. Existing `.env` sets the Serverless URL, so the app will refuse to start until the user edits `.env` (intended).
- **Official requirement mapping:** REQ-01
- **Demo relevance:** All

## DAAVA-002 — Track a safe `.env.example`

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Security/Config · **Planned day:** 1 · **Estimated effort:** 0.5 h
- **Objective:** Contributors can see every setting without seeing any secret.
- **Current state (verified 2026-11-30):** `.env.*` in `.gitignore` also ignores `.env.example`; the file exists only locally and is untracked.
- **Required change:** Add `!.env.example` / `!**/.env.example` negation; create the example with every key and empty secret values.
- **Files / modules:** `.gitignore, apps/daava/backend/.env.example`
- **Dependencies:** DAAVA-001
- **Implementation instructions:** Edit `.gitignore`; write the example from `Settings` fields; run `git check-ignore -v` to confirm it is no longer ignored and `.env` still is.
- **Acceptance criteria:** `git check-ignore apps/daava/backend/.env` exits 0; `git check-ignore apps/daava/backend/.env.example` exits 1; example contains no value longer than a placeholder.
- **Tests required:** `scripts/secret_scan.py` (DAAVA-005) passes on the example.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** —
- **Demo relevance:** —

## DAAVA-003 — Create the Daava Python project

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Infrastructure · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** One reproducible environment for backend, tests and scripts.
- **Current state (verified 2026-11-30):** No `pyproject.toml` for Daava; tests only run via ad-hoc `uv run --with pytest`. Old plan (Task 4) adds an OpenAI SDK and SQLAlchemy, which nothing needs.
- **Required change:** uv project, Python 3.12: `fastapi`, `uvicorn`, `pydantic>=2`, `sie-sdk==0.11.1`, `pypdf`, `httpx`; dev: `pytest`. Depend on `starter_kit` as a local path package for `kit.*`. No OpenAI, Anthropic or ORM dependency.
- **Files / modules:** `apps/daava/pyproject.toml, apps/daava/uv.lock`
- **Dependencies:** DAAVA-001 · **Unblocks:** DAAVA-004, DAAVA-009, DAAVA-032
- **Implementation instructions:** `uv init --package` in `apps/daava`; add deps; add `[tool.pytest.ini_options]` with `testpaths` and a `live_local` marker skipped by default.
- **Acceptance criteria:** `cd apps/daava && uv run pytest -q` passes the 5 existing tests; `import kit.india` works inside the project.
- **Tests required:** Existing 5 config tests; new `test_kit_importable`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: `starter_kit` path-dependency packaging. Fallback: add `starter_kit` to `PYTHONPATH` in pytest config.
- **Official requirement mapping:** REQ-01
- **Demo relevance:** All

## DAAVA-004 — One-command check script

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Infrastructure · **Planned day:** 1 · **Estimated effort:** 0.5 h
- **Objective:** A single gate every task must pass before it is marked done.
- **Current state (verified 2026-11-30):** Two test suites, run differently, no single entry point.
- **Required change:** Script runs starter_kit tests, Daava tests and the secret scan; exits non-zero on any failure.
- **Files / modules:** `scripts/check.sh`
- **Dependencies:** DAAVA-003 · **Unblocks:** DAAVA-005
- **Implementation instructions:** Bash with `set -euo pipefail`; no network; print a one-line summary per suite.
- **Acceptance criteria:** `./scripts/check.sh` exits 0 on a clean tree and non-zero when a test is broken on purpose.
- **Tests required:** Manual negative check recorded in IMPLEMENTATION_PROGRESS.md.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** —
- **Demo relevance:** —

## DAAVA-005 — Secret scanner for the working tree

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Security/Config · **Planned day:** 1 · **Estimated effort:** 1 h
- **Objective:** Catch keys before they are committed, without printing them.
- **Current state (verified 2026-11-30):** Audit scan (2026-11-30) found no live secret in tracked files or history; nothing prevents a future commit of one.
- **Required change:** Pattern scan (sk-*, long base64/hex near KEY/TOKEN/SECRET, `API=`) over tracked + staged files; allow-list fixture paths; output path:line and type only, never the value.
- **Files / modules:** `scripts/secret_scan.py`
- **Dependencies:** DAAVA-004
- **Implementation instructions:** Python stdlib; allow-list `research/_sources/**` vendor examples and fictional PII fixtures explicitly; wire into `check.sh`.
- **Acceptance criteria:** A planted fake key in a temp file is reported with path and type and no value; the current tree passes.
- **Tests required:** `test_secret_scan_masks_value`, `test_secret_scan_allowlist`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low. False positives in vendor docs are handled by allow-list.
- **Official requirement mapping:** —
- **Demo relevance:** —

## DAAVA-006 — Mark overclaims and fabricated numbers in existing docs

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Documentation · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** No document claims more than the code proves.
- **Current state (verified 2026-11-30):** Traceability marks all 13 requirements "Ready" against files that do not exist; EVALUATION_PLAN lists baseline numbers with no script; DEMO_SCRIPT claims $0.03/claim unmeasured; RISK_REGISTER cites a wrong path/default; PROJECT_DECISION quotes an organizer sentence absent from the official file.
- **Required change:** Add a dated status banner at the top of each file pointing to `docs/implementation/`. Do not delete or rewrite the original text (preserve-originals rule).
- **Files / modules:** `docs/REQUIREMENTS_TRACEABILITY.md, docs/EVALUATION_PLAN.md, docs/DEMO_SCRIPT.md, docs/RISK_REGISTER.md, docs/ARCHITECTURE.md, docs/PROJECT_DECISION.md`
- **Dependencies:** none · **Unblocks:** DAAVA-007
- **Implementation instructions:** Banner: "Audit 2026-11-30: statuses/numbers below are planning targets, not results. See docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md." Strike nothing; annotate each unsupported number inline with `[unmeasured]`.
- **Acceptance criteria:** Every listed file starts with the banner; `grep -n "Ready" REQUIREMENTS_TRACEABILITY.md` lines are covered by the banner; no original sentence removed (`git diff --stat` shows only additions).
- **Tests required:** Review only (docs).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** All
- **Demo relevance:** All

## DAAVA-007 — Freeze one canonical set of five demo cases

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Demo · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** One spec that fixtures, tests, UI and README all follow.
- **Current state (verified 2026-11-30):** PROJECT_DECISION and the research dossier disagree (₹1,200 vs ₹1,040; "biscuit" vs "Maggi"; Nov 18 vs Nov 25/28 dates; abstention margin 0.10 vs 0.15).
- **Required change:** Write the 5 cases: input format, language, expected status, reason codes, expected entitlement (as a formula over fixture data, not a hard-coded result).
- **Files / modules:** `docs/implementation/DEMO_CASES_SPEC.md`
- **Dependencies:** DAAVA-006 · **Unblocks:** DAAVA-008, DAAVA-075
- **Implementation instructions:** Use fictional brands and parties. Cover >=3 formats (text, voice, PDF + CSV) and >=2 languages (English, Hinglish/Hindi). Record each disagreement and which value was chosen. **Needs team sign-off** (DECISION-03).
- **Acceptance criteria:** Spec maps each official demo bullet to a case; every expected amount is derivable from fixture rows by hand.
- **Tests required:** Becomes the source for `tests/e2e/test_demo_cases.py` (DAAVA-075).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: team may prefer the original numbers; cheap to change before fixtures exist.
- **Official requirement mapping:** D1–D5
- **Demo relevance:** All

## DAAVA-008 — Write the scheme rules specification

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 1 · **Estimated effort:** 2 h
- **Objective:** Unambiguous, testable rule definitions before code.
- **Current state (verified 2026-11-30):** ARCHITECTURE R-104 adds "applicable GST" generically, contradicting the brief; no precise rule semantics exist.
- **Required change:** Define R-101 validity window, R-102 slab, R-103 duplicate, R-104 eligibility, R-105 ledger reconciliation, R-106 approval threshold: inputs, Decimal rounding (ROUND_HALF_UP to paise), timezone (IST), boundary behaviour, reason codes.
- **Files / modules:** `docs/implementation/RULES_SPEC.md`
- **Dependencies:** DAAVA-007 · **Unblocks:** DAAVA-022, DAAVA-023
- **Implementation instructions:** Decide GST explicitly: entitlement computed on the scheme's stated base; GST treatment is out of scope unless the circular states it [ours].
- **Acceptance criteria:** Each rule has: formula, inclusive/exclusive boundaries, 2+ worked examples, reason code string.
- **Tests required:** Worked examples become parametrised tests in DAAVA-022…027.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-08, REQ-09
- **Demo relevance:** D3

## DAAVA-009 — Money and quantity value types

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Domain Model · **Planned day:** 1 · **Estimated effort:** 1 h
- **Objective:** No float ever touches money.
- **Current state (verified 2026-11-30):** `models/` holds only a docstring.
- **Required change:** `Money` (Decimal paise-exact, INR), `Quantity` (Decimal + unit: case/piece), parsing from strings via `kit.india.parse_amount`, formatting via `kit.india.fmt_inr`.
- **Files / modules:** `apps/daava/backend/models/money.py`
- **Dependencies:** DAAVA-003 · **Unblocks:** DAAVA-010, DAAVA-011, DAAVA-013
- **Implementation instructions:** Pydantic v2 types; reject floats at construction; arithmetic returns `Money`; rounding only via one helper.
- **Acceptance criteria:** `Money("12 hazaar") == Money("12000")`; float input raises; `fmt_inr` gives `₹12,000.00`.
- **Tests required:** `test_money.py`: parsing, rounding, float rejection, Devanagari digits.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-04
- **Demo relevance:** All

## DAAVA-010 — Scheme model

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Domain Model · **Planned day:** 1 · **Estimated effort:** 1 h
- **Objective:** Typed representation of a trade-scheme circular.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** `Scheme` (id, brand, valid_from, valid_to, region, eligible SKUs, slabs, payout basis), `Slab` (min_qty, max_qty, payout_per_unit), each field carrying an `EvidenceRef`.
- **Files / modules:** `apps/daava/backend/models/scheme.py`
- **Dependencies:** DAAVA-009 · **Unblocks:** DAAVA-012, DAAVA-017
- **Implementation instructions:** Validators: valid_from <= valid_to, slabs non-overlapping and sorted.
- **Acceptance criteria:** Invalid circulars (overlapping slabs, reversed dates) raise validation errors.
- **Tests required:** `test_scheme_model.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-04
- **Demo relevance:** D1, D3

## DAAVA-011 — ERP master and ledger models

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Domain Model · **Planned day:** 1 · **Estimated effort:** 1 h
- **Objective:** Typed catalogue, parties, invoices and ledger history.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** `Sku` (code, name, aliases, pack size), `Party` (id, name, aliases, fictional GSTIN), `InvoiceLine`, `LedgerEntry` (incl. past credit notes).
- **Files / modules:** `apps/daava/backend/models/erp.py`
- **Dependencies:** DAAVA-009 · **Unblocks:** DAAVA-012, DAAVA-016, DAAVA-018, DAAVA-043
- **Implementation instructions:** GSTIN validated with `kit.india` checksum; aliases normalised lower-case NFC.
- **Acceptance criteria:** Bad GSTIN checksum rejected; aliases deduplicated.
- **Tests required:** `test_erp_model.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-04
- **Demo relevance:** D1, D2

## DAAVA-012 — Claim, evidence and status state machine

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Domain Model · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** A claim that always knows its evidence and its legal next states.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** `EvidenceRef` (doc id, sha256, page, char span, quote), `ClaimLine`, `Claim`, `ClaimStatus` {DRAFT, NEEDS_CLARIFICATION, ON_HOLD, PENDING_APPROVAL, APPROVED, REJECTED, SUBMITTED} with an explicit transition table.
- **Files / modules:** `apps/daava/backend/models/claim.py`
- **Dependencies:** DAAVA-010, DAAVA-011 · **Unblocks:** DAAVA-014, DAAVA-015, DAAVA-022, DAAVA-023, DAAVA-040
- **Implementation instructions:** Transitions only via `claim.transition(to, actor, reason)`; illegal transition raises; APPROVED requires a human actor.
- **Acceptance criteria:** DRAFT->APPROVED directly raises; every ClaimLine has >=1 EvidenceRef.
- **Tests required:** `test_claim_state_machine.py` (full transition table).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-04, REQ-12, REQ-13
- **Demo relevance:** All

## DAAVA-013 — Inbound and outbound message models

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Domain Model · **Planned day:** 2 · **Estimated effort:** 1 h
- **Objective:** One shape for everything that comes in or goes out.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** `InboundMessage` (channel, format, detected language/script, raw ref, sender), `OutboundMessage` (language, text, structured payload, guard verdict, approval id).
- **Files / modules:** `apps/daava/backend/models/message.py`
- **Dependencies:** DAAVA-009 · **Unblocks:** DAAVA-015, DAAVA-037, DAAVA-038, DAAVA-059
- **Implementation instructions:** Enums for format {text, voice, pdf, image, csv} and language {en, hi-Latn (Hinglish), hi-Deva}.
- **Acceptance criteria:** Outbound without a guard verdict cannot be marked sendable.
- **Tests required:** `test_message_model.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-02, REQ-06, REQ-07
- **Demo relevance:** All

## DAAVA-014 — Export JSON Schemas for the dossier and outbound payload

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Domain Model · **Planned day:** 1 · **Estimated effort:** 0.5 h
- **Objective:** Machine-checkable structured output.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Generate JSON Schema from the Pydantic models; commit them; test that outputs validate.
- **Files / modules:** `apps/daava/backend/models/schemas.py, apps/daava/schemas/*.json`
- **Dependencies:** DAAVA-012 · **Unblocks:** DAAVA-058
- **Implementation instructions:** `model_json_schema()`; a test fails if committed schema drifts from the model.
- **Acceptance criteria:** Schemas committed; drift test present.
- **Tests required:** `test_schemas_in_sync.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-13
- **Demo relevance:** D5

## DAAVA-015 — SQLite store with append-only audit log

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Persistence · **Planned day:** 2 · **Estimated effort:** 2 h
- **Objective:** Claims, messages and audit survive a restart; audit rows cannot be edited.
- **Current state (verified 2026-11-30):** Only a `database_url` setting exists.
- **Required change:** stdlib `sqlite3`; tables messages, claims (JSON column), approvals, audit (append-only, hash-chained).
- **Files / modules:** `apps/daava/backend/store/db.py`
- **Dependencies:** DAAVA-012, DAAVA-013 · **Unblocks:** DAAVA-024, DAAVA-056, DAAVA-063, DAAVA-065
- **Implementation instructions:** Each audit row stores sha256(prev_hash + row); a verify function detects tampering. Fresh DB per test via tmp path.
- **Acceptance criteria:** Round-trip a claim; tampering with an audit row is detected.
- **Tests required:** `test_store.py`, `test_audit_chain.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-08, REQ-12
- **Demo relevance:** All

## DAAVA-016 — Synthetic SKU catalogue with multilingual aliases

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Synthetic Data · **Planned day:** 1 · **Estimated effort:** 2 h
- **Objective:** A catalogue where messy names have a right answer.
- **Current state (verified 2026-11-30):** `data/catalogs/` is empty.
- **Required change:** 40–60 SKUs from fictional brands; aliases in English, Hinglish and Devanagari; deliberate near-duplicates (pack sizes, flavours).
- **Files / modules:** `apps/daava/data/catalogs/skus.csv, data/catalogs/README.md`
- **Dependencies:** DAAVA-011 · **Unblocks:** DAAVA-017, DAAVA-018, DAAVA-019, DAAVA-021, DAAVA-034
- **Implementation instructions:** Fictional brand names only (no real trademarks or business data — CLAUDE.md rule). Document generation steps.
- **Acceptance criteria:** File loads into `Sku` models with zero errors; >=10 near-duplicate pairs exist.
- **Tests required:** `test_fixture_catalogue_loads.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-05
- **Demo relevance:** D1, D2

## DAAVA-017 — Synthetic scheme circulars (PDF) with ground truth

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Synthetic Data · **Planned day:** 1 · **Estimated effort:** 2 h
- **Objective:** Realistic text-layer PDFs whose fields are known exactly.
- **Current state (verified 2026-11-30):** Empty.
- **Required change:** 3–5 circulars (one Hindi/English bilingual), each with a `.truth.json` matching the `Scheme` model.
- **Files / modules:** `apps/daava/data/circulars/*.pdf, *.truth.json, scripts/make_circulars.py`
- **Dependencies:** DAAVA-010, DAAVA-016 · **Unblocks:** DAAVA-018, DAAVA-019, DAAVA-021, DAAVA-044
- **Implementation instructions:** Generate with a small PDF writer (add `fpdf2` as a dev dependency); keep the generator in the repo so data is reproducible.
- **Acceptance criteria:** Each PDF's truth JSON validates as `Scheme`; text extraction finds every slab number.
- **Tests required:** `test_circular_fixtures.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low. Devanagari font embedding may need a bundled OFL font.
- **Official requirement mapping:** REQ-02, REQ-04
- **Demo relevance:** D1, D3

## DAAVA-018 — Synthetic ERP ledger and invoices with traps

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Synthetic Data · **Planned day:** 1 · **Estimated effort:** 2 h
- **Objective:** History the rules can actually decide on.
- **Current state (verified 2026-11-30):** Empty.
- **Required change:** Invoice lines, past credit notes and payments for 5–8 fictional retailers; planted traps: an invoice after scheme expiry, a duplicate line, an already-credited line, an ineligible SKU.
- **Files / modules:** `apps/daava/data/ledgers/*.csv, data/ledgers/README.md`
- **Dependencies:** DAAVA-011, DAAVA-016, DAAVA-017 · **Unblocks:** DAAVA-021
- **Implementation instructions:** CSV columns mirror a generic ERP export [ours]; every trap is listed in the README with the rule it should trigger.
- **Acceptance criteria:** Loads into `InvoiceLine`/`LedgerEntry` with zero errors; each trap documented.
- **Tests required:** `test_ledger_fixtures.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-02, REQ-08
- **Demo relevance:** D1, D3, D4

## DAAVA-019 — Synthetic WhatsApp text messages (EN / Hinglish / Devanagari)

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Synthetic Data · **Planned day:** 2 · **Estimated effort:** 2 h
- **Objective:** Messy, labelled inbound text in at least two languages.
- **Current state (verified 2026-11-30):** Empty.
- **Required change:** 40–60 messages: id, text, language, expected SKU/party/scheme refs or `ABSTAIN`, expected amounts.
- **Files / modules:** `apps/daava/data/messages/*.jsonl`
- **Dependencies:** DAAVA-016, DAAVA-017 · **Unblocks:** DAAVA-020, DAAVA-021, DAAVA-045
- **Implementation instructions:** Write by hand plus templated variants; keep labels independent of model output.
- **Acceptance criteria:** Each language has >=12 messages; >=8 are intentionally ambiguous.
- **Tests required:** `test_message_fixtures.py` (schema + counts).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: small n; report it as such.
- **Official requirement mapping:** REQ-02, REQ-03
- **Demo relevance:** D2, D3

## DAAVA-020 — Voice-note fixtures

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Synthetic Data · **Planned day:** 4 · **Estimated effort:** 2 h
- **Objective:** Real or clearly labelled synthetic voice notes with reference transcripts.
- **Current state (verified 2026-11-30):** Empty. Recording protocol exists at research/pre_december_5/experiments/data/speech/RECORDING_PROTOCOL.md.
- **Required change:** 8–15 clips from consenting team members (Hindi/Hinglish + English) per the protocol; synthetic TTS clips allowed but labelled `synthetic` and reported separately.
- **Files / modules:** `apps/daava/data/audio/*, data/audio/README.md`
- **Dependencies:** DAAVA-019 · **Unblocks:** DAAVA-041
- **Implementation instructions:** Store consent note per clip; no third-party voices.
- **Acceptance criteria:** Every clip has a reference transcript and a consent/synthetic flag.
- **Tests required:** `test_audio_fixtures.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: depends on team members recording.
- **Official requirement mapping:** REQ-02, REQ-03
- **Demo relevance:** D2

## DAAVA-021 — Dataset manifest and held-out split

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Evaluation · **Planned day:** 2 · **Estimated effort:** 1 h
- **Objective:** Prevent tuning on test data; make every metric reproducible.
- **Current state (verified 2026-11-30):** No datasets, no split.
- **Required change:** Manifest with file sha256, n per split (dev/test), language counts; test split frozen.
- **Files / modules:** `apps/daava/data/MANIFEST.json, scripts/make_manifest.py`
- **Dependencies:** DAAVA-016, DAAVA-017, DAAVA-018, DAAVA-019 · **Unblocks:** DAAVA-051, DAAVA-071
- **Implementation instructions:** Deterministic split by hashed id; thresholds may only be tuned on `dev`.
- **Acceptance criteria:** Manifest regenerates byte-identically; test ids never appear in tuning scripts.
- **Tests required:** `test_manifest_stable.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** All
- **Demo relevance:** All

## DAAVA-022 — Rule R-101: scheme validity window

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 1 · **Estimated effort:** 1 h
- **Objective:** Hold claims whose invoice falls outside the scheme window.
- **Current state (verified 2026-11-30):** `rules/` holds only a docstring.
- **Required change:** Pure function `(invoice_date, scheme) -> RuleResult(pass|hold, code, evidence)`.
- **Files / modules:** `apps/daava/backend/rules/validity.py`
- **Dependencies:** DAAVA-008, DAAVA-012 · **Unblocks:** DAAVA-024, DAAVA-025, DAAVA-027
- **Implementation instructions:** IST dates; inclusive bounds per RULES_SPEC.
- **Acceptance criteria:** Boundary days pass; day after `valid_to` -> `R-101_DATE_EXPIRED`.
- **Tests required:** Parametrised tests from RULES_SPEC worked examples.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-08
- **Demo relevance:** D4

## DAAVA-023 — Rule R-102: slab entitlement computation

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** Exact Decimal entitlement from quantity and slabs.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** `compute_slab(qty, slabs) -> (Money, slab_id)`; payout basis per spec.
- **Files / modules:** `apps/daava/backend/rules/slabs.py`
- **Dependencies:** DAAVA-008, DAAVA-012 · **Unblocks:** DAAVA-027
- **Implementation instructions:** No floats; single rounding at line total.
- **Acceptance criteria:** Worked examples match to the paisa; qty below first slab -> zero with reason.
- **Tests required:** Parametrised + randomised (seeded) property checks: monotonic in qty.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-08
- **Demo relevance:** D1

## DAAVA-024 — Rule R-103: duplicate claim detection

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 3 · **Estimated effort:** 1 h
- **Objective:** Never pay the same invoice line twice.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Detect same (party, invoice no, sku) already claimed or credited in ledger history/store.
- **Files / modules:** `apps/daava/backend/rules/duplicates.py`
- **Dependencies:** DAAVA-015, DAAVA-022 · **Unblocks:** DAAVA-026
- **Implementation instructions:** Normalise invoice numbers (strip spaces, case).
- **Acceptance criteria:** Planted duplicate in fixtures is held with `R-103_DUPLICATE`.
- **Tests required:** `test_rule_duplicates.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-08
- **Demo relevance:** D4

## DAAVA-025 — Rule R-104: SKU / region / party eligibility

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 3 · **Estimated effort:** 1 h
- **Objective:** Only eligible SKUs and parties earn entitlement.
- **Current state (verified 2026-11-30):** Missing; ARCHITECTURE's GST rule is out of scope per RULES_SPEC.
- **Required change:** Check SKU in scheme list, party region/class match.
- **Files / modules:** `apps/daava/backend/rules/eligibility.py`
- **Dependencies:** DAAVA-022
- **Implementation instructions:** Return the failing attribute in the reason.
- **Acceptance criteria:** Ineligible SKU fixture -> `R-104_INELIGIBLE` with the attribute named.
- **Tests required:** `test_rule_eligibility.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-08
- **Demo relevance:** D4

## DAAVA-026 — Rule R-105: ledger reconciliation

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 3 · **Estimated effort:** 1.5 h
- **Objective:** Claimed quantity never exceeds invoiced minus already-credited quantity.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Compare claim lines to invoice lines and credit-note history.
- **Files / modules:** `apps/daava/backend/rules/reconcile.py`
- **Dependencies:** DAAVA-024
- **Implementation instructions:** Partial fills allowed: approve the reconcilable part, hold the rest.
- **Acceptance criteria:** Over-claim fixture yields a partial entitlement plus a hold line.
- **Tests required:** `test_rule_reconcile.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-08
- **Demo relevance:** D1, D4

## DAAVA-027 — Entitlement calculator (rule orchestration)

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** One deterministic function from (claim lines, scheme, ledger) to per-line decisions.
- **Current state (verified 2026-11-30):** `engine/` holds only a docstring.
- **Required change:** Run rules in a fixed order; collect `RuleResult`s; compute totals; never call a model.
- **Files / modules:** `apps/daava/backend/engine/entitlement.py`
- **Dependencies:** DAAVA-022, DAAVA-023 · **Unblocks:** DAAVA-028, DAAVA-029, DAAVA-053, DAAVA-058
- **Implementation instructions:** Rules registered in a list so later rules (024–026, 028) plug in without changing callers.
- **Acceptance criteria:** Day-1 slice: circular + ledger + invoice -> entitlement with reason codes and evidence for every line.
- **Tests required:** `test_entitlement_slice.py` (the Day-1 vertical slice).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-08, REQ-09
- **Demo relevance:** D1, D4

## DAAVA-028 — Rule R-106: human-approval policy

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** HITL · **Planned day:** 3 · **Estimated effort:** 1 h
- **Objective:** Every money-committing decision lands in PENDING_APPROVAL.
- **Current state (verified 2026-11-30):** `human_approval_required` flag exists in config; nothing uses it.
- **Required change:** Any non-zero entitlement -> PENDING_APPROVAL; above a high-value threshold (config) -> also flagged for senior approver.
- **Files / modules:** `apps/daava/backend/rules/approval_policy.py`
- **Dependencies:** DAAVA-027 · **Unblocks:** DAAVA-056, DAAVA-063
- **Implementation instructions:** No bypass flag in production mode; tests prove the gate.
- **Acceptance criteria:** No code path reaches APPROVED without an approval record.
- **Tests required:** `test_approval_policy.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-12
- **Demo relevance:** D5

## DAAVA-029 — Deterministic explanation builder

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** Every decision explains itself with citations, without an LLM.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Template rationale per reason code, citing scheme clause quote, invoice line and rule id; EN and Hinglish/Hindi variants.
- **Files / modules:** `apps/daava/backend/engine/explain.py`
- **Dependencies:** DAAVA-027 · **Unblocks:** DAAVA-056, DAAVA-058, DAAVA-059
- **Implementation instructions:** Numbers inserted from `Money` objects only.
- **Acceptance criteria:** Every ClaimLine in the slice has a rationale naming its rule and evidence quote.
- **Tests required:** `test_explain.py` (numbers in text == numbers in data).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-09
- **Demo relevance:** D1, D4

## DAAVA-030 — Bring local SIE up with cached models and record a smoke result

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** SIE · **Planned day:** 1 · **Estimated effort:** 3 h
- **Objective:** At least one E-level, $0 call per SIE primitive Daava uses (encode, score, extract, transcribe).
- **Current state (verified 2026-11-30):** Every local SIE experiment on 2026-11-19 ended BLOCKED (network errors, 900 s load timeouts). The server is not running now. Cached in `.sie-local/hf-cache`: bge-m3, Qwen3-Reranker-0.6B, deberta zero-shot, whisper-large-v3-turbo, gliner_multi_pii-v1, arctic-embed-l-v2, e5-large, mdeberta.
- **Required change:** Start with `HF_HUB_OFFLINE=1` and the private cache; preload one model at a time with a long timeout; write `sie_smoke.py` that calls each primitive once and records latency.
- **Files / modules:** `start_sie_local.sh, scripts/sie_smoke.py, docs/implementation/IMPLEMENTATION_PROGRESS.md`
- **Dependencies:** none · **Unblocks:** DAAVA-031, DAAVA-032
- **Implementation instructions:** Keep `SIE_DISK_CACHE_ENABLED=false` and the private cache (CLAUDE.md incident). Use `remote="forbid"`. Record cold- and warm-start latency.
- **Acceptance criteria:** `sie_smoke.py` returns OK for encode (bge-m3) and score (reranker-0.6B) at minimum; results JSON saved with timestamp.
- **Tests required:** `pytest -m live_local tests/live/test_sie_smoke.py` (skipped by default).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** **High — critical-path blocker.** If local SIE cannot serve, REQ-01 fails. Fallback: DECISION-01 (use the free $20 Serverless credits) — needs user approval.
- **Official requirement mapping:** REQ-01
- **Demo relevance:** All

## DAAVA-031 — Obtain a local extraction model

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** SIE · **Planned day:** 2 · **Estimated effort:** 1 h
- **Objective:** An SIE `extract` model available locally.
- **Current state (verified 2026-11-30):** `fastino/gliner2-large-v1` failed to download (network); not in cache.
- **Required change:** Download gliner2-large-v1 (or `urchade/gliner_multi-v2.1`) into the private cache.
- **Files / modules:** `.sie-local/hf-cache (not committed)`
- **Dependencies:** DAAVA-030 · **Unblocks:** DAAVA-044
- **Implementation instructions:** **Download needs explicit user approval** (file download rule). State model name, source (Hugging Face) and size before downloading.
- **Acceptance criteria:** `sie_smoke.py extract` returns spans for a fixture circular.
- **Tests required:** Live smoke (opt-in).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: size/network. Fallback: deterministic regex extraction + local LLM (still must keep >=1 SIE use).
- **Official requirement mapping:** REQ-01, REQ-04
- **Demo relevance:** D1, D2

## DAAVA-032 — Daava SIE client wrapper

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** SIE · **Planned day:** 2 · **Estimated effort:** 2 h
- **Objective:** One place where Daava touches SIE.
- **Current state (verified 2026-11-30):** `sie/` holds only a docstring. `starter_kit/kit/sie.py` already has a budget-guarded, traced client with a fake backend.
- **Required change:** Thin wrapper over `kit.sie` exposing `embed`, `rerank`, `extract`, `transcribe`, `classify`; `remote="forbid"`; per-call trace (model, ms, served_by, credits).
- **Files / modules:** `apps/daava/backend/sie/client.py`
- **Dependencies:** DAAVA-003, DAAVA-030 · **Unblocks:** DAAVA-033, DAAVA-034, DAAVA-041, DAAVA-044, DAAVA-045
- **Implementation instructions:** Reuse, don't fork, `kit.sie`. Raise a typed `SieUnavailable` so callers can fall back deterministically.
- **Acceptance criteria:** With fake backend all methods return typed results; with budget 0 + Serverless URL the client refuses.
- **Tests required:** `test_sie_client.py` (fake backend).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-01
- **Demo relevance:** All

## DAAVA-033 — SIE contract tests (fake + opt-in live)

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** SIE · **Planned day:** 2 · **Estimated effort:** 1 h
- **Objective:** Catch SDK signature drift (dossier snippets use wrong signatures).
- **Current state (verified 2026-11-30):** None.
- **Required change:** Assert request shapes against `sie_sdk` 0.11.1 (`encode(model, [Item], output_types, is_query)`, `extract(model, Item, labels/output_schema)`).
- **Files / modules:** `apps/daava/backend/tests/test_sie_contract.py, tests/live/`
- **Dependencies:** DAAVA-032
- **Implementation instructions:** Live tests behind `-m live_local`; never hit Serverless.
- **Acceptance criteria:** Fake-backend tests pass offline; live tests pass when local server is up.
- **Tests required:** Self.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-01
- **Demo relevance:** —

## DAAVA-034 — Catalogue index: BM25 + bge-m3 dense (RRF)

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Matching · **Planned day:** 2 · **Estimated effort:** 2 h
- **Objective:** Find candidate SKUs/parties for a messy mention across scripts.
- **Current state (verified 2026-11-30):** `kit/retrieval.py` provides `HybridIndex` (BM25, dense, RRF, rerank, explain-why).
- **Required change:** Build `HybridIndex` over names + aliases; cache embeddings on disk (data/, git-ignored).
- **Files / modules:** `apps/daava/backend/matching/index.py`
- **Dependencies:** DAAVA-016, DAAVA-032 · **Unblocks:** DAAVA-035, DAAVA-047, DAAVA-048
- **Implementation instructions:** Dense stage optional so BM25-only remains the baseline.
- **Acceptance criteria:** Top-5 contains the right SKU for >= baseline share of dev mentions (measured, not assumed).
- **Tests required:** `test_index.py` with fake embeddings.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: cross-script (Devanagari) recall unmeasured.
- **Official requirement mapping:** REQ-05
- **Demo relevance:** D1, D2

## DAAVA-035 — Reranker stage (Qwen3-Reranker-0.6B) and score normalisation

- **Priority:** P1 · **MoSCoW:** Should · **Workstream:** Matching · **Planned day:** 2 · **Estimated effort:** 1.5 h
- **Objective:** Sharper top-1 and a usable confidence signal.
- **Current state (verified 2026-11-30):** Reranker cached locally; never run successfully here.
- **Required change:** Rerank top-20; map scores to [0,1] (sigmoid/softmax over candidates) and expose top-1/top-2 margin.
- **Files / modules:** `apps/daava/backend/matching/rerank.py`
- **Dependencies:** DAAVA-034 · **Unblocks:** DAAVA-052
- **Implementation instructions:** Keep only if ablation (DAAVA-073) shows a gain over BM25+dense.
- **Acceptance criteria:** Returns calibrated-looking scores and margin per mention.
- **Tests required:** `test_rerank.py` (fake scores), live smoke.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium.
- **Official requirement mapping:** REQ-05, REQ-06
- **Demo relevance:** D2

## DAAVA-036 — Decide the guard model under zero spend (DECISION-02)

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Messaging/Guard · **Planned day:** 1 · **Estimated effort:** 1 h
- **Objective:** A guard model that runs every outbound message at $0, or an explicit user decision to spend free credits.
- **Current state (verified 2026-11-30):** Plan uses `Qwen3Guard-Gen-4B`, which is Serverless-only (paid). No free local guard model has been tested.
- **Required change:** Evaluate options: (a) a guard model via local Ollama (e.g. a Llama-Guard or Qwen3Guard GGUF build — availability U); (b) Qwen3Guard via local SIE if it loads (U); (c) Serverless Qwen3Guard on the free $20 promotional credits (conflicts with the user's zero-spend rule).
- **Files / modules:** `docs/implementation/decisions/GUARD_MODEL.md`
- **Dependencies:** none · **Unblocks:** DAAVA-037
- **Implementation instructions:** Write the options with evidence level; **user decides**. Do not download or call anything paid without approval.
- **Acceptance criteria:** Decision record signed off by the user.
- **Tests required:** None (decision).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** **High.** REQ-11 says "a guard model"; a regex filter alone likely does not satisfy it [ours].
- **Official requirement mapping:** REQ-11
- **Demo relevance:** D5

## DAAVA-037 — Outbound guard (fail-closed)

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Messaging/Guard · **Planned day:** 4 · **Estimated effort:** 2.5 h
- **Objective:** No message leaves without a Safe verdict.
- **Current state (verified 2026-11-30):** Missing. Dossier snippet uses a substring check that lets "Controversial" through.
- **Required change:** Model check (per DECISION-02) + deterministic checks: amounts in text equal dossier amounts, no PII beyond recipient's own, no payment promise without approval id.
- **Files / modules:** `apps/daava/backend/guard/outbound.py`
- **Dependencies:** DAAVA-013, DAAVA-036 · **Unblocks:** DAAVA-061
- **Implementation instructions:** Parse verdict strictly: only exact `Safe` passes; parse error, timeout or model down -> block (fail-closed, `outbound_safety_fail_closed`).
- **Acceptance criteria:** Unsafe, Controversial, malformed and timeout cases all block; Safe passes; every verdict logged.
- **Tests required:** `test_guard.py` with stubbed model outputs incl. injection-shaped text.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** High until DECISION-02 resolved.
- **Official requirement mapping:** REQ-11
- **Demo relevance:** D1–D5

## DAAVA-038 — Ingestion router

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Ingestion · **Planned day:** 2 · **Estimated effort:** 1 h
- **Objective:** Every input lands as an `InboundMessage` with a known format.
- **Current state (verified 2026-11-30):** `ingestion/` holds only a docstring.
- **Required change:** Detect by MIME + magic bytes: text, audio (ogg/opus/mp3/wav), PDF, image, CSV; reject others.
- **Files / modules:** `apps/daava/backend/ingestion/router.py`
- **Dependencies:** DAAVA-013 · **Unblocks:** DAAVA-039, DAAVA-041, DAAVA-042, DAAVA-060
- **Implementation instructions:** Size limits and allow-listed types (security).
- **Acceptance criteria:** Each fixture type routes correctly; an .exe renamed .pdf is rejected.
- **Tests required:** `test_router.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-02
- **Demo relevance:** All

## DAAVA-039 — Text normaliser: script, numbers, dates

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Ingestion · **Planned day:** 2 · **Estimated effort:** 1.5 h
- **Objective:** Clean, typed numbers and dates from Hinglish and Devanagari text.
- **Current state (verified 2026-11-30):** `kit.india` has `script_of`, `parse_amount` (lakh/crore/hazaar/Devanagari), `resolve_date`.
- **Required change:** Wrap kit functions; tag language (en / hi-Latn / hi-Deva) per message.
- **Files / modules:** `apps/daava/backend/ingestion/normalize.py`
- **Dependencies:** DAAVA-038 · **Unblocks:** DAAVA-045
- **Implementation instructions:** Relative dates resolve against message timestamp, not wall clock.
- **Acceptance criteria:** "60 peti", "साठ", "12 hazaar", "kal" parse correctly in tests.
- **Tests required:** `test_normalize.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-03, REQ-04
- **Demo relevance:** D2, D3

## DAAVA-040 — PDF ingestion with page and span evidence

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Ingestion · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** Text from digital PDFs with traceable locations.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** `pypdf` text per page; keep char offsets so extracted fields cite page+span; sha256 the file.
- **Files / modules:** `apps/daava/backend/ingestion/pdf.py`
- **Dependencies:** DAAVA-012 · **Unblocks:** DAAVA-044
- **Implementation instructions:** Detect no-text-layer PDFs and mark `needs_ocr` instead of guessing.
- **Acceptance criteria:** Fixture circular yields text with page numbers; scanned PDF is flagged, not hallucinated.
- **Tests required:** `test_pdf_ingest.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-02
- **Demo relevance:** D1, D5

## DAAVA-041 — Voice ingestion via local SIE Whisper

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Ingestion · **Planned day:** 4 · **Estimated effort:** 2 h
- **Objective:** Voice notes become text with timestamps as evidence.
- **Current state (verified 2026-11-30):** Whisper-large-v3-turbo cached; local load timed out at 900 s on 2026-11-19.
- **Required change:** `transcribe` via SIE; fallback to Kapso-provided transcript when present; store segments.
- **Files / modules:** `apps/daava/backend/ingestion/voice.py`
- **Dependencies:** DAAVA-020, DAAVA-032, DAAVA-038 · **Unblocks:** DAAVA-062
- **Implementation instructions:** If ASR is unavailable, mark message `needs_transcript` and ask the human; never invent text.
- **Acceptance criteria:** WER reported on fixture clips (with n and synthetic/real split).
- **Tests required:** `test_voice.py` (fake backend), live opt-in.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** High: local Whisper load reliability. Fallback: Kapso transcript path keeps voice as a format.
- **Official requirement mapping:** REQ-02, REQ-03
- **Demo relevance:** D2

## DAAVA-042 — Photo / scanned-document ingestion

- **Priority:** P2 · **MoSCoW:** Could · **Workstream:** Ingestion · **Planned day:** 5 · **Estimated effort:** 2 h
- **Objective:** Optional 4th input format.
- **Current state (verified 2026-11-30):** GLM-OCR is Serverless-only (paid). No local OCR tested.
- **Required change:** Only if DECISION-01 allows or a free local OCR is approved; otherwise keep as documented limitation.
- **Files / modules:** `apps/daava/backend/ingestion/image.py`
- **Dependencies:** DAAVA-038
- **Implementation instructions:** Do not let this block REQ-02: text + voice + PDF + CSV already exceed three formats.
- **Acceptance criteria:** Either working with measured accuracy, or listed as not supported in README.
- **Tests required:** `test_image.py` if built.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low (optional).
- **Official requirement mapping:** REQ-02
- **Demo relevance:** —

## DAAVA-043 — ERP / ledger CSV ingestion

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Ingestion · **Planned day:** 1 · **Estimated effort:** 1 h
- **Objective:** Structured export as an input format.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Parse CSV into `InvoiceLine`/`LedgerEntry` with row-level errors reported, not dropped.
- **Files / modules:** `apps/daava/backend/ingestion/ledger_csv.py`
- **Dependencies:** DAAVA-011
- **Implementation instructions:** Decimal parsing; reject rows with bad dates/amounts with row numbers.
- **Acceptance criteria:** Fixture ledger imports fully; a corrupted row reports its line number.
- **Tests required:** `test_ledger_csv.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-02
- **Demo relevance:** D1

## DAAVA-044 — Scheme-circular field extraction

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Extraction · **Planned day:** 2 · **Estimated effort:** 3 h
- **Objective:** PDF circular -> `Scheme` with evidence for each field.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Deterministic first pass (regex for dates, ₹ amounts, slab tables) + SIE `extract` for SKU/brand/region mentions; local LLM only as a last-resort fallback.
- **Files / modules:** `apps/daava/backend/extraction/circular.py`
- **Dependencies:** DAAVA-017, DAAVA-031, DAAVA-032, DAAVA-040 · **Unblocks:** DAAVA-046, DAAVA-049, DAAVA-053
- **Implementation instructions:** Every extracted value must be found verbatim (after normalisation) in the source span (verifier DAAVA-046).
- **Acceptance criteria:** Field-level F1 on circular fixtures reported with n; all slab numbers exact.
- **Tests required:** `test_extract_circular.py` against truth JSON.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium.
- **Official requirement mapping:** REQ-04
- **Demo relevance:** D1

## DAAVA-045 — Claim-message field extraction

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Extraction · **Planned day:** 2 · **Estimated effort:** 2.5 h
- **Objective:** Text/voice transcript -> typed claim request (party, SKU mentions, qty, invoice refs, dates).
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Normaliser for numbers/dates + SIE extract for entity mentions; mentions passed to matching, never resolved here.
- **Files / modules:** `apps/daava/backend/extraction/message.py`
- **Dependencies:** DAAVA-019, DAAVA-032, DAAVA-039 · **Unblocks:** DAAVA-046, DAAVA-047, DAAVA-053
- **Implementation instructions:** Keep raw mention strings for the abstention question.
- **Acceptance criteria:** Per-field F1 per language on dev set, reported with n.
- **Tests required:** `test_extract_message.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: Hinglish entity recall unknown.
- **Official requirement mapping:** REQ-04
- **Demo relevance:** D1–D3

## DAAVA-046 — Extraction verifier

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Extraction · **Planned day:** 2 · **Estimated effort:** 1 h
- **Objective:** Drop any value the source does not contain.
- **Current state (verified 2026-11-30):** `kit.agent` supports verifiers; none for Daava.
- **Required change:** Check each value appears in its cited span; arithmetic consistency (qty × rate = total where stated); dates parse.
- **Files / modules:** `apps/daava/backend/extraction/verify.py`
- **Dependencies:** DAAVA-044, DAAVA-045
- **Implementation instructions:** Failures mark the field `unverified` and route to clarification, never silently fixed.
- **Acceptance criteria:** A planted hallucinated amount is rejected.
- **Tests required:** `test_extract_verify.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-04
- **Demo relevance:** All

## DAAVA-047 — SKU matcher with confidence

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Matching · **Planned day:** 2 · **Estimated effort:** 2 h
- **Objective:** Messy product mention -> catalogue SKU + confidence + why.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Exact alias hit first; else hybrid retrieval (+ rerank when kept); return top-k with scores and the matched alias/evidence.
- **Files / modules:** `apps/daava/backend/matching/sku.py`
- **Dependencies:** DAAVA-034, DAAVA-045 · **Unblocks:** DAAVA-049, DAAVA-050, DAAVA-052, DAAVA-053
- **Implementation instructions:** Never return a single answer without a score.
- **Acceptance criteria:** Dev-set top-1 accuracy and coverage reported per language.
- **Tests required:** `test_match_sku.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium.
- **Official requirement mapping:** REQ-05, REQ-06
- **Demo relevance:** D1, D2

## DAAVA-048 — Party / retailer matcher

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Matching · **Planned day:** 3 · **Estimated effort:** 1.5 h
- **Objective:** "Gupta ji ki dukaan" -> right retailer, or abstain.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Fuzzy name + phone/GSTIN (fictional) exact keys outrank fuzzy text.
- **Files / modules:** `apps/daava/backend/matching/party.py`
- **Dependencies:** DAAVA-034
- **Implementation instructions:** Same confidence/margin contract as SKU matcher.
- **Acceptance criteria:** Dev-set accuracy reported.
- **Tests required:** `test_match_party.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-05, REQ-06
- **Demo relevance:** D2

## DAAVA-049 — Scheme resolver

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Matching · **Planned day:** 3 · **Estimated effort:** 1 h
- **Objective:** Which circular does this claim belong to?
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Filter by SKU eligibility and date overlap, then rank; abstain on ties.
- **Files / modules:** `apps/daava/backend/matching/scheme.py`
- **Dependencies:** DAAVA-044, DAAVA-047
- **Implementation instructions:** Deterministic filter before any model.
- **Acceptance criteria:** Correct scheme on all 5 demo cases; tie -> abstain.
- **Tests required:** `test_match_scheme.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-05
- **Demo relevance:** D1

## DAAVA-050 — Abstention policy

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Matching · **Planned day:** 3 · **Estimated effort:** 1.5 h
- **Objective:** Ask instead of guessing.
- **Current state (verified 2026-11-30):** Docs disagree: margin 0.10 (PROJECT_DECISION) vs 0.15 (ARCHITECTURE); threshold 0.75 untested.
- **Required change:** `decide(candidates) -> Match | Abstain(question_options)` using threshold + top-1/top-2 margin from config, values set by DAAVA-051.
- **Files / modules:** `apps/daava/backend/matching/abstain.py`
- **Dependencies:** DAAVA-047 · **Unblocks:** DAAVA-051, DAAVA-053, DAAVA-057
- **Implementation instructions:** Abstain also on missing mandatory fields and on unverified extraction.
- **Acceptance criteria:** Ambiguous demo case -> NEEDS_CLARIFICATION with top-2 options; clear cases match.
- **Tests required:** `test_abstain.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-07
- **Demo relevance:** D3

## DAAVA-051 — Calibrate thresholds on the dev split

- **Priority:** P1 · **MoSCoW:** Should · **Workstream:** Evaluation · **Planned day:** 3 · **Estimated effort:** 1.5 h
- **Objective:** Thresholds chosen from data, not from docs.
- **Current state (verified 2026-11-30):** No calibration data.
- **Required change:** Sweep threshold/margin on dev; pick by precision-at-coverage target stated in advance; save curve JSON.
- **Files / modules:** `scripts/calibrate_abstention.py, evals/results/`
- **Dependencies:** DAAVA-021, DAAVA-050
- **Implementation instructions:** Never touch the test split.
- **Acceptance criteria:** Results JSON with n, chosen values, precision and coverage; config updated.
- **Tests required:** Script is deterministic (seeded).
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: tiny n — report as indicative only.
- **Official requirement mapping:** REQ-06, REQ-07
- **Demo relevance:** D3

## DAAVA-052 — Matching baseline vs model ablation

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Evaluation · **Planned day:** 6 · **Estimated effort:** 1.5 h
- **Objective:** Keep only SIE models that beat the deterministic baseline (CLAUDE.md rule).
- **Current state (verified 2026-11-30):** Phase-3 baseline: BM25 NDCG@5 0.716 on 36 fictional docs (different task).
- **Required change:** BM25-only vs +bge-m3 vs +reranker on the frozen test split; per language.
- **Files / modules:** `evals/matching_ablation.py`
- **Dependencies:** DAAVA-035, DAAVA-047, DAAVA-071 · **Unblocks:** DAAVA-073
- **Implementation instructions:** Use `kit.evals.ablation`; report n and caveat.
- **Acceptance criteria:** Table committed; any model that does not beat baseline is switched off in config.
- **Tests required:** Self.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: if no model beats BM25, SIE use shifts to ASR/extract/guard (still REQ-01).
- **Official requirement mapping:** REQ-01, REQ-05
- **Demo relevance:** —

## DAAVA-053 — Register Daava tools

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Agent · **Planned day:** 3 · **Estimated effort:** 2 h
- **Objective:** The planner acts only through typed, validated tools.
- **Current state (verified 2026-11-30):** `kit.tools` provides `@reg.tool` typed tools.
- **Required change:** Tools: ingest, extract_circular, extract_message, match_sku, match_party, resolve_scheme, compute_entitlement, build_dossier, draft_reply, request_approval.
- **Files / modules:** `apps/daava/backend/agent/tools.py`
- **Dependencies:** DAAVA-027, DAAVA-044, DAAVA-045, DAAVA-047, DAAVA-050 · **Unblocks:** DAAVA-054, DAAVA-055
- **Implementation instructions:** No tool sends messages or commits money; those go through guard + approval.
- **Acceptance criteria:** Each tool validates input/output types; errors return `is_error`.
- **Tests required:** `test_agent_tools.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-05, REQ-08
- **Demo relevance:** All

## DAAVA-054 — Planner: local Ollama + scripted fallback

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Agent · **Planned day:** 3 · **Estimated effort:** 2 h
- **Objective:** Free planning with a deterministic offline fallback for demo safety.
- **Current state (verified 2026-11-30):** `kit.llm.LocalPlanner` (Ollama, $0) and `ScriptedPlanner` exist. Ollama lists `qwen3.5:2b`, `gemma4:e2b` (`gemma-4-e4b-it` not in `ollama list`).
- **Required change:** System prompt from the official Track 1 wording; planner selects tools; scripted plan per demo case for fallback.
- **Files / modules:** `apps/daava/backend/agent/planner.py`
- **Dependencies:** DAAVA-053 · **Unblocks:** DAAVA-056
- **Implementation instructions:** LLM never computes money or dates (kit rule). Model chosen by eval, not by feel.
- **Acceptance criteria:** End-to-end run with `KIT_PLANNER=scripted` and with `local` both produce a valid dossier on case 1.
- **Tests required:** `test_planner_scripted.py`; local run recorded as E with n.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: 2B models skip optional tools — keep checks in verifiers.
- **Official requirement mapping:** —
- **Demo relevance:** All

## DAAVA-055 — Agent verifiers

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Agent · **Planned day:** 3 · **Estimated effort:** 1.5 h
- **Objective:** The agent cannot finish with a wrong or unsafe result.
- **Current state (verified 2026-11-30):** `kit.agent` runs verifiers and one repair turn.
- **Required change:** Verifiers: totals recomputed equal; every line has evidence; reply language == inbound language; no APPROVED without approval record; no outbound without guard verdict.
- **Files / modules:** `apps/daava/backend/agent/verifiers.py`
- **Dependencies:** DAAVA-053 · **Unblocks:** DAAVA-056
- **Implementation instructions:** Failure after repair turn -> ON_HOLD for a human, not success.
- **Acceptance criteria:** Each verifier has a failing fixture that it catches.
- **Tests required:** `test_verifiers.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-04, REQ-08, REQ-10, REQ-12
- **Demo relevance:** All

## DAAVA-056 — Claim pipeline orchestration

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Agent · **Planned day:** 3 · **Estimated effort:** 2.5 h
- **Objective:** Inbound message -> finished claim ready for approval, with trace.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Deterministic spine: ingest -> extract -> verify -> match/abstain -> rules -> dossier -> reply draft -> guard -> approval queue; planner used for intent and clarification turns.
- **Files / modules:** `apps/daava/backend/engine/pipeline.py`
- **Dependencies:** DAAVA-015, DAAVA-028, DAAVA-029, DAAVA-054, DAAVA-055 · **Unblocks:** DAAVA-057, DAAVA-064, DAAVA-065, DAAVA-071, DAAVA-075
- **Implementation instructions:** Every step writes an audit row; idempotent on message id.
- **Acceptance criteria:** Case 1 runs end-to-end from fixture to PENDING_APPROVAL with dossier and guarded reply.
- **Tests required:** `test_pipeline_case1.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium.
- **Official requirement mapping:** REQ-02…REQ-13
- **Demo relevance:** All

## DAAVA-057 — Clarification loop

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Agent · **Planned day:** 4 · **Estimated effort:** 2 h
- **Objective:** Ask a specific question, then resume the same claim on the answer.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Question lists top-2 options in the sender's language; reply mapped back to the pending claim (conversation state in store).
- **Files / modules:** `apps/daava/backend/engine/clarify.py`
- **Dependencies:** DAAVA-050, DAAVA-056, DAAVA-059 · **Unblocks:** DAAVA-075
- **Implementation instructions:** Timeout -> stays NEEDS_CLARIFICATION; never auto-picks.
- **Acceptance criteria:** Ambiguous case resolves after a fixture reply and continues to PENDING_APPROVAL.
- **Tests required:** `test_clarify.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium.
- **Official requirement mapping:** REQ-07, REQ-10
- **Demo relevance:** D3

## DAAVA-058 — Claim dossier builder

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Financial Engine · **Planned day:** 1 · **Estimated effort:** 1.5 h
- **Objective:** One JSON artefact a distributor accountant can verify.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Dossier = claim, lines, decisions, reason codes, rationale, evidence refs (doc sha256, page, span, quote), totals, status, audit pointer.
- **Files / modules:** `apps/daava/backend/engine/dossier.py`
- **Dependencies:** DAAVA-014, DAAVA-027, DAAVA-029
- **Implementation instructions:** Validate against committed schema before returning.
- **Acceptance criteria:** Day-1 slice outputs a schema-valid dossier whose totals match engine output.
- **Tests required:** `test_dossier.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-13
- **Demo relevance:** D1, D5

## DAAVA-059 — Reply in the sender's language

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Messaging/Guard · **Planned day:** 4 · **Estimated effort:** 2 h
- **Objective:** Answer in English, Hinglish or Devanagari Hindi as the sender wrote.
- **Current state (verified 2026-11-30):** Missing.
- **Required change:** Deterministic templates per status × language with numbers injected from data; optional local-LLM rephrase that the guard and number-verifier must re-check.
- **Files / modules:** `apps/daava/backend/messaging/reply.py`
- **Dependencies:** DAAVA-013, DAAVA-029 · **Unblocks:** DAAVA-057, DAAVA-075
- **Implementation instructions:** Language detection from DAAVA-039; Hinglish uses Latin script.
- **Acceptance criteria:** Each demo case reply is in the inbound language and contains exactly the dossier numbers.
- **Tests required:** `test_reply_language.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-06, REQ-10
- **Demo relevance:** D1–D5

## DAAVA-060 — Kapso webhook receiver (mock-first)

- **Priority:** P1 · **MoSCoW:** Should · **Workstream:** Messaging/Kapso · **Planned day:** 4 · **Estimated effort:** 1.5 h
- **Objective:** Accept WhatsApp events safely.
- **Current state (verified 2026-11-30):** `kit.mocks` has `verify_signature`, `parse_webhook`, `Deduper`, `fake_kapso_event`; local mock harness verified 11/11 earlier.
- **Required change:** HMAC-SHA256 of raw body vs `X-Webhook-Signature`; dedupe `X-Idempotency-Key`; handle batch envelope; return 2xx fast.
- **Files / modules:** `apps/daava/backend/api/webhooks.py`
- **Dependencies:** DAAVA-038, DAAVA-064 · **Unblocks:** DAAVA-062, DAAVA-079
- **Implementation instructions:** Reject when `KAPSO_WEBHOOK_SECRET` is empty (it is empty today).
- **Acceptance criteria:** Bad signature -> 401; replay -> processed once; batch of 3 -> 3 messages.
- **Tests required:** `test_webhook.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-02
- **Demo relevance:** D2

## DAAVA-061 — Outbound sender with dry-run default

- **Priority:** P1 · **MoSCoW:** Should · **Workstream:** Messaging/Kapso · **Planned day:** 4 · **Estimated effort:** 1.5 h
- **Objective:** Nothing reaches a real phone during build or demo unless deliberately enabled.
- **Current state (verified 2026-11-30):** Missing. Live Kapso keys exist in the git-ignored `.env`.
- **Required change:** Mock sender by default (writes to outbox table); live mode requires `DAAVA_LIVE_SEND=1` + sandbox number allow-list + guard Safe + approval id when money is mentioned.
- **Files / modules:** `apps/daava/backend/messaging/sender.py`
- **Dependencies:** DAAVA-037, DAAVA-063 · **Unblocks:** DAAVA-079
- **Implementation instructions:** No live sends in tests or audit; live mode only with explicit user approval at the time.
- **Acceptance criteria:** Default config never performs network sends (asserted by test with network blocked).
- **Tests required:** `test_sender_dry_run.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: accidental live send — mitigated by default-off + allow-list.
- **Official requirement mapping:** REQ-10, REQ-11, REQ-12
- **Demo relevance:** All

## DAAVA-062 — Kapso media handling (mock)

- **Priority:** P2 · **MoSCoW:** Could · **Workstream:** Messaging/Kapso · **Planned day:** 5 · **Estimated effort:** 1 h
- **Objective:** Fetch voice media promptly or use the provided transcript.
- **Current state (verified 2026-11-30):** Media URLs expire after ~5 min (dossier/D).
- **Required change:** Download within window (mocked), hash and store; prefer `kapso.transcript` when present.
- **Files / modules:** `apps/daava/backend/messaging/media.py`
- **Dependencies:** DAAVA-041, DAAVA-060
- **Implementation instructions:** Expired URL -> ask sender to resend; never fail silently.
- **Acceptance criteria:** Mocked expired-URL path produces a resend request.
- **Tests required:** `test_media.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-02
- **Demo relevance:** D2

## DAAVA-063 — Approval gate integration

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** HITL · **Planned day:** 3 · **Estimated effort:** 1.5 h
- **Objective:** Money moves only after a named human approves.
- **Current state (verified 2026-11-30):** `kit.approvals.ApprovalGate` (request -> approve/reject -> execute; audited; no double execution).
- **Required change:** Wrap ApprovalGate with store persistence; record approver, time, reason; execution = mark APPROVED + create debit-note record (mock).
- **Files / modules:** `apps/daava/backend/hitl/approvals.py`
- **Dependencies:** DAAVA-015, DAAVA-028 · **Unblocks:** DAAVA-061, DAAVA-064, DAAVA-068, DAAVA-075
- **Implementation instructions:** Double approve is idempotent; reject requires reason.
- **Acceptance criteria:** High-value demo case stays PENDING_APPROVAL until approved via API.
- **Tests required:** `test_approvals.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-12
- **Demo relevance:** D5

## DAAVA-064 — FastAPI application

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** API · **Planned day:** 4 · **Estimated effort:** 2 h
- **Objective:** HTTP surface for UI, webhooks and demo.
- **Current state (verified 2026-11-30):** `api/` holds only a docstring.
- **Required change:** Endpoints: POST /api/inbound, GET /api/claims, GET /api/claims/{id}, POST /api/approvals/{id}/approve|reject, GET /api/claims/{id}/trace, POST /webhooks/kapso, GET /health.
- **Files / modules:** `apps/daava/backend/api/app.py`
- **Dependencies:** DAAVA-056, DAAVA-063 · **Unblocks:** DAAVA-060, DAAVA-067, DAAVA-070, DAAVA-079
- **Implementation instructions:** Bind 127.0.0.1; request size limits; Pydantic I/O.
- **Acceptance criteria:** OpenAPI lists all endpoints; case 1 runs via HTTP.
- **Tests required:** `test_api.py` with TestClient.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-13
- **Demo relevance:** All

## DAAVA-065 — Trace and audit export

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Observability · **Planned day:** 4 · **Estimated effort:** 1 h
- **Objective:** Show exactly what the agent did, step by step.
- **Current state (verified 2026-11-30):** `kit.telemetry` Trace records ms, $, model, served_by.
- **Required change:** Persist trace per claim; export JSON; redact PII in logs via `kit.india` redaction.
- **Files / modules:** `apps/daava/backend/engine/trace.py`
- **Dependencies:** DAAVA-015, DAAVA-056 · **Unblocks:** DAAVA-069
- **Implementation instructions:** credits field always recorded (0 on local).
- **Acceptance criteria:** Trace for case 1 lists each step with model and latency.
- **Tests required:** `test_trace.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-09, REQ-13
- **Demo relevance:** All

## DAAVA-066 — Decide UI stack (DECISION-04)

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Frontend · **Planned day:** 1 · **Estimated effort:** 0.5 h
- **Objective:** Pick the smallest UI that shows the demo well.
- **Current state (verified 2026-11-30):** `apps/daava/frontend/src/` is empty; plan says Next.js; starter_kit has a working single-file trace UI.
- **Required change:** Recommendation [ours]: single-file HTML + vanilla JS served by FastAPI (no npm build). Next.js only if the team has spare capacity.
- **Files / modules:** `docs/implementation/decisions/UI_STACK.md`
- **Dependencies:** none · **Unblocks:** DAAVA-067
- **Implementation instructions:** Team signs off.
- **Acceptance criteria:** Decision recorded.
- **Tests required:** None.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** —
- **Demo relevance:** All

## DAAVA-067 — Claims inbox and dossier view

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Frontend · **Planned day:** 5 · **Estimated effort:** 3 h
- **Objective:** An accountant sees each claim with evidence beside every number.
- **Current state (verified 2026-11-30):** Empty.
- **Required change:** List with status chips; detail shows lines, confidence, reason codes, rationale, evidence quotes with page refs, reply text, guard verdict.
- **Files / modules:** `apps/daava/frontend/ (per DECISION-04)`
- **Dependencies:** DAAVA-064, DAAVA-066 · **Unblocks:** DAAVA-068, DAAVA-069
- **Implementation instructions:** Render data from API only; no hard-coded demo values.
- **Acceptance criteria:** All 5 demo cases display correctly from live API data.
- **Tests required:** Manual walkthrough checklist + one smoke test that the page loads.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-06, REQ-09, REQ-13
- **Demo relevance:** All

## DAAVA-068 — Approval console

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Frontend · **Planned day:** 5 · **Estimated effort:** 1.5 h
- **Objective:** Approve/reject with reason; money locked until then.
- **Current state (verified 2026-11-30):** Empty.
- **Required change:** Buttons call approval endpoints; show approver and timestamp; disable after action.
- **Files / modules:** `apps/daava/frontend/`
- **Dependencies:** DAAVA-063, DAAVA-067
- **Implementation instructions:** Visible "money locked" state for PENDING_APPROVAL.
- **Acceptance criteria:** Approving the high-value case moves it to APPROVED and records approver.
- **Tests required:** API test + manual check.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-12
- **Demo relevance:** D5

## DAAVA-069 — Trace timeline view

- **Priority:** P2 · **MoSCoW:** Should · **Workstream:** Frontend · **Planned day:** 5 · **Estimated effort:** 1.5 h
- **Objective:** Show judges each SIE call and rule decision.
- **Current state (verified 2026-11-30):** starter_kit `app/static/index.html` already renders traces.
- **Required change:** Port the starter_kit timeline to claim traces.
- **Files / modules:** `apps/daava/frontend/`
- **Dependencies:** DAAVA-065, DAAVA-067
- **Implementation instructions:** Show model name, latency, served_by.
- **Acceptance criteria:** Timeline renders for case 1.
- **Tests required:** Manual.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** REQ-01, REQ-09
- **Demo relevance:** All

## DAAVA-070 — Demo control panel and reset

- **Priority:** P1 · **MoSCoW:** Should · **Workstream:** Demo · **Planned day:** 5 · **Estimated effort:** 1.5 h
- **Objective:** Repeatable demo from a clean state.
- **Current state (verified 2026-11-30):** None.
- **Required change:** Endpoint/script to reset DB and replay the 5 fixture inputs; scripted-planner toggle.
- **Files / modules:** `apps/daava/backend/api/demo.py, frontend`
- **Dependencies:** DAAVA-064 · **Unblocks:** DAAVA-078
- **Implementation instructions:** Disabled unless `DAAVA_ENV=development`.
- **Acceptance criteria:** Reset + replay yields identical dossiers twice in a row.
- **Tests required:** `test_demo_reset_deterministic.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** —
- **Demo relevance:** All

## DAAVA-071 — Evaluation harness

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Evaluation · **Planned day:** 6 · **Estimated effort:** 2 h
- **Objective:** Every metric in README comes from a script and a stated n.
- **Current state (verified 2026-11-30):** `kit.evals` provides run_eval/ablation/to_markdown (n, per-language, p50/p95, $/item, caveat). docs/evals/ is empty.
- **Required change:** Suites: extraction F1, matching top-1 + abstain precision/coverage, rule decisions exact-match, end-to-end status/total match, guard block rate on adversarial set.
- **Files / modules:** `evals/run_evals.py, evals/results/`
- **Dependencies:** DAAVA-021, DAAVA-056 · **Unblocks:** DAAVA-052, DAAVA-072
- **Implementation instructions:** Run on frozen test split; save JSON with git SHA and dataset hashes.
- **Acceptance criteria:** One command produces all tables; results JSON committed.
- **Tests required:** Self + `test_eval_harness_smoke.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** All
- **Demo relevance:** All

## DAAVA-072 — Run end-to-end evaluation and record results

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Evaluation · **Planned day:** 6 · **Estimated effort:** 1.5 h
- **Objective:** Honest measured numbers, failures included.
- **Current state (verified 2026-11-30):** No results exist.
- **Required change:** Run harness; paste `to_markdown()` tables with n, per-language rows and caveats.
- **Files / modules:** `evals/results/*.json, docs/implementation/IMPLEMENTATION_PROGRESS.md`
- **Dependencies:** DAAVA-071 · **Unblocks:** DAAVA-073, DAAVA-074, DAAVA-076, DAAVA-080
- **Implementation instructions:** Report failures and abstentions as they are.
- **Acceptance criteria:** Results committed; numbers in README match JSON.
- **Tests required:** None extra.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: numbers may be unflattering — report anyway.
- **Official requirement mapping:** All
- **Demo relevance:** All

## DAAVA-073 — Ablation report: with vs without each SIE model

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Evaluation · **Planned day:** 6 · **Estimated effort:** 1 h
- **Objective:** Show what SIE adds, per model.
- **Current state (verified 2026-11-30):** None.
- **Required change:** Use `kit.evals.ablation` across embed/rerank/extract/ASR toggles.
- **Files / modules:** `evals/results/ablation.json`
- **Dependencies:** DAAVA-052, DAAVA-072
- **Implementation instructions:** Disable models that lose; document.
- **Acceptance criteria:** Table with deltas and n committed.
- **Tests required:** None extra.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium.
- **Official requirement mapping:** REQ-01
- **Demo relevance:** —

## DAAVA-074 — Latency and cold-start measurement

- **Priority:** P2 · **MoSCoW:** Should · **Workstream:** Evaluation · **Planned day:** 6 · **Estimated effort:** 1 h
- **Objective:** Know demo timing risk.
- **Current state (verified 2026-11-30):** None.
- **Required change:** p50/p95 per step warm, plus first-call cold start per model.
- **Files / modules:** `evals/results/latency.json`
- **Dependencies:** DAAVA-072
- **Implementation instructions:** Local hardware stated (Apple MPS).
- **Acceptance criteria:** Numbers recorded with hardware note.
- **Tests required:** None.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** —
- **Demo relevance:** —

## DAAVA-075 — Five demo-case fixtures and end-to-end tests

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Demo · **Planned day:** 6 · **Estimated effort:** 2 h
- **Objective:** The five official demo bullets are reproducible tests.
- **Current state (verified 2026-11-30):** No fixtures.
- **Required change:** Inputs per DEMO_CASES_SPEC; tests assert status, reason codes, language and that totals equal the rule engine's output on fixture data.
- **Files / modules:** `apps/daava/data/demo/, tests/e2e/test_demo_cases.py`
- **Dependencies:** DAAVA-007, DAAVA-056, DAAVA-057, DAAVA-059, DAAVA-063 · **Unblocks:** DAAVA-076, DAAVA-078
- **Implementation instructions:** Expected values derived from fixtures, not typed into app code (no hard-coded demo results).
- **Acceptance criteria:** All 5 pass in scripted mode; local-model mode run recorded.
- **Tests required:** Self.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium.
- **Official requirement mapping:** D1–D5
- **Demo relevance:** D1–D5

## DAAVA-076 — README with the mandatory four lines

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Documentation · **Planned day:** 7 · **Estimated effort:** 2 h
- **Objective:** Meet the mandatory README structure and explain honestly.
- **Current state (verified 2026-11-30):** No README for Daava; repo has no root README.
- **Required change:** First four lines exactly: Workflow / Input / Action / Proof. Then run steps, architecture, SIE models used, measured results with n, limitations, zero-spend setup.
- **Files / modules:** `apps/daava/README.md (and repo README pointer)`
- **Dependencies:** DAAVA-072, DAAVA-075 · **Unblocks:** DAAVA-077, DAAVA-080
- **Implementation instructions:** Copy format verbatim from the official text.
- **Acceptance criteria:** First four lines match the required labels; all numbers link to result JSON.
- **Tests required:** `test_readme_header.py` checks the first four line prefixes.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** README rule
- **Demo relevance:** D6

## DAAVA-077 — "What already exists" competitor statement

- **Priority:** P1 · **MoSCoW:** Must · **Workstream:** Documentation · **Planned day:** 7 · **Estimated effort:** 1 h
- **Objective:** Name the closest product and what Daava handles that it doesn't, with sources.
- **Current state (verified 2026-11-30):** PROJECT_DECISION names Enable and Flintfox; WINNING_STRATEGY names VipraTech, Wipro Promax, Bizom, BeatRoute; market statistics unsourced.
- **Required change:** Pick one closest product; cite its public page; list concrete differences (WhatsApp/voice/Hinglish inputs, distributor-side evidence dossier).
- **Files / modules:** `apps/daava/README.md#what-already-exists`
- **Dependencies:** DAAVA-076 · **Unblocks:** DAAVA-080
- **Implementation instructions:** Every claim gets a URL in 12_SOURCE_REGISTER.md; drop unsourced statistics.
- **Acceptance criteria:** Section present with URLs; no unsourced numbers.
- **Tests required:** Review.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** D6
- **Demo relevance:** D6

## DAAVA-078 — Recorded demo fallback

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Demo · **Planned day:** 7 · **Estimated effort:** 1.5 h
- **Objective:** A demo that survives a model or network failure.
- **Current state (verified 2026-11-30):** DEMO_SCRIPT exists; no recording.
- **Required change:** Record a run in scripted mode (and one in local mode if stable); label which is which.
- **Files / modules:** `demo/recording/, docs/DEMO_SCRIPT.md (append)`
- **Dependencies:** DAAVA-070, DAAVA-075 · **Unblocks:** DAAVA-080
- **Implementation instructions:** No editing that changes results.
- **Acceptance criteria:** Video file + note stating mode, date, commit SHA.
- **Tests required:** None.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** D1–D6
- **Demo relevance:** All

## DAAVA-079 — Security hardening pass

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Security/Config · **Planned day:** 5 · **Estimated effort:** 2 h
- **Objective:** No obvious hole in a judged demo.
- **Current state (verified 2026-11-30):** Not started beyond config masking.
- **Required change:** Localhost bind, upload size/type limits, path traversal checks, PII redaction in logs, no secrets in logs/traces, prompt-injection fixtures hit the guard, dependency pin review.
- **Files / modules:** `apps/daava/backend/api/, apps/daava/backend/ingestion/`
- **Dependencies:** DAAVA-060, DAAVA-061, DAAVA-064 · **Unblocks:** DAAVA-080
- **Implementation instructions:** Run DAAVA-005 scanner; grep logs from a full demo run for key prefixes and fixture Aadhaar numbers.
- **Acceptance criteria:** Checklist in SECURITY_AUDIT.md all ticked with evidence.
- **Tests required:** `test_security_limits.py`, `test_logs_redacted.py`.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Low.
- **Official requirement mapping:** —
- **Demo relevance:** —

## DAAVA-080 — Submission verification

- **Priority:** P0 · **MoSCoW:** Must · **Workstream:** Submission · **Planned day:** 7 · **Estimated effort:** 2 h
- **Objective:** Submit only what is proven.
- **Current state (verified 2026-11-30):** —
- **Required change:** Re-run `check.sh` and evals on a clean clone; update the requirement matrix with evidence levels; build zip excluding `.env`, `.sie-local`, caches.
- **Files / modules:** `docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md, submission zip`
- **Dependencies:** DAAVA-072, DAAVA-076, DAAVA-077, DAAVA-078, DAAVA-079
- **Implementation instructions:** Every REQ row points to code + test + result; any row still U is stated as a limitation.
- **Acceptance criteria:** Clean-clone run passes; zip contains no secret (scanner); deadline met (2026-12-07).
- **Tests required:** Full suite.
- **Definition of done:** standard DoD (top of file) + acceptance criteria above.
- **Risk:** Medium: time pressure.
- **Official requirement mapping:** All
- **Demo relevance:** All
