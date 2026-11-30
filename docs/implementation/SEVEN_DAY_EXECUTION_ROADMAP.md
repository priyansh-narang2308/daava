# Seven-day execution roadmap

- **Window:** Day 1 = Tue 2026-12-01 … Day 7 = Mon 2026-12-07.
- **Deadline:** submission deadline 2026-12-07 (official). Day 7 is a submission day, not a build day.
- **Estimates:**
  - 80 tasks, **~124 focused hours** in total, about 31 h per person for a team of 4.
  - With fewer people, cut Could/Should items first (see TASK_DEPENDENCIES.md, MoSCoW).
- **Critical path:** 32.5 h sequential:
  001 → 003 → 009 → 011 → 016 → 017 → 019 → 045 → 047 → 050 → 053 → 054 → 056 → 057 → 075 → 076 → 077 → 080.

Each task follows the protocol in NEXT_TASK.md: one task at a time, `scripts/check.sh` green, and progress logged.

## Day 0 (today, 2026-11-30): decisions only, no code

The user/team answers DECISION-01…05 (RISK_AND_BLOCKER_REGISTER.md). Day 1 can start without them except DECISION-03 (demo numbers), which DAAVA-007 needs by mid-Day 1.

## Day 1 (Dec 1): foundation and the deterministic vertical slice (~35 h)

**Goal:** scheme circular PDF + ERP ledger CSV + invoice → deterministic rules → entitlement → evidence-backed dossier JSON. No model involved.

| Stream | Tasks |
|---|---|
| A: safety and project | 001 config zero-spend · 002 `.env.example` · 003 pyproject · 004 check script · 005 secret scan |
| B: specs | 006 doc banners · 007 demo cases · 008 rules spec |
| C: domain | 009 money · 010 scheme · 011 ERP · 012 claim/state machine · 014 JSON schemas |
| D: data | 016 catalogue · 017 circular PDFs · 018 ledger with traps |
| E: engine slice | 040 PDF ingest · 043 CSV ingest · 022 R-101 · 023 R-102 · 027 entitlement · 029 explain · 058 dossier |
| F: SIE (parallel, blocker) | 030 local SIE smoke |
| Decisions | 036 guard-model options write-up · 066 UI stack |

**Exit test:** `test_entitlement_slice.py` passes. A fixture circular and ledger produce a schema-valid dossier with an evidence ref on every line. `sie_smoke.py` shows encode + score OK, **or** the blocker is escalated (DECISION-01).

Scope note: with fewer than 4 people, move 004, 005, 006 and 014 to Day 2. 030 must still start on Day 1.

## Day 2 (Dec 2): perception (~25 h)

| Tasks | Purpose |
|---|---|
| 013, 015 | message models, SQLite + audit chain |
| 019, 021 | text messages fixture, manifest + frozen split |
| 031 (needs approval), 032, 033 | extraction model, SIE client, contract tests |
| 038, 039 | router, normaliser |
| 044, 045, 046 | circular + message extraction, verifier |
| 034, 035, 047 | hybrid index, reranker, SKU matcher |

**Exit test:** a Hinglish message produces typed fields and SKU candidates with scores, through local SIE (or the fake backend in CI).

## Day 3 (Dec 3): rules complete, abstention, agent (~20 h)

| Tasks | Purpose |
|---|---|
| 024, 025, 026, 028 | duplicates, eligibility, reconciliation, approval policy |
| 048, 049, 050, 051 | party + scheme matching, abstention, calibration (dev split only) |
| 053, 054, 055, 056 | tools, planner (Ollama + scripted), verifiers, pipeline |
| 063 | approval gate |

**Exit test:** demo case 1 runs end to end in scripted mode to PENDING_APPROVAL. The ambiguous case abstains.

## Day 4 (Dec 4): messaging, guard, voice, API (~17 h)

| Tasks | Purpose |
|---|---|
| 037 | guard (needs DECISION-02 by now) |
| 059, 057 | reply in sender's language, clarification loop |
| 060, 061 | Kapso webhook (mock), sender dry-run |
| 020, 041 | voice fixtures, Whisper ingest |
| 064, 065 | FastAPI app, trace export |

**Exit test:** all outbound messages pass through the guard, and a blocked message never reaches the outbox. Voice works as an input format, via SIE Whisper or the Kapso transcript.

## Day 5 (Dec 5): UI and hardening (~13 h)

067 inbox + dossier · 068 approvals · 069 trace timeline · 070 demo reset · 079 security pass · (042 photo, 062 media: Could)

**Exit test:** a judge can run the five cases from the UI, with no hard-coded values.

## Day 6 (Dec 6): evaluation and demo cases (~9 h + buffer)

071 harness · 072 run evals · 052/073 ablation · 074 latency · 075 five demo e2e tests

**Exit test:** results JSON committed with n, per-language rows and caveats. Any SIE model that loses to its baseline is switched off.

The rest of the day is **buffer** for slips on the critical path.

## Day 7 (Dec 7): submission

076 README (four mandatory lines first) · 077 competitor statement · 078 recorded fallback demo · 080 clean-clone verification and zip

**Exit test:** every REQ row in REQUIREMENT_IMPLEMENTATION_MATRIX.md is Done (E), or listed in the README as a limitation. Submit before the deadline.

## Cut lines (if behind)

1. Drop Could: 042 photo, 062 media.
2. Drop Should: 069 timeline, 074 latency, 070 demo panel (use a script instead), 035 reranker (BM25 + dense only), 051 calibration (use the documented default and say so).
3. **Never drop:** 001, 030, 037 (guard), 050 (abstain), 063 (approval), 058 (dossier), 059 (language), 075 (demo tests), 076 (README), 080.
