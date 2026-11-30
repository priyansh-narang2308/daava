# Markdown documentation audit

- **Audited:** 2026-11-30.
- **Scope:** 92 first-party Markdown files, plus 100 saved vendor files under `research/_sources/`. The vendor files are reference copies; I checked them for secrets only.
- **Rule followed:** no original document was edited or deleted by this audit. Fixes are proposed as tasks (mainly DAAVA-006), and those fixes only *add* banners.
- **Labels:**
  - **Authoritative**: use as the source of truth.
  - **Current**: accurate today.
  - **Outdated**: superseded by later facts.
  - **Overclaims**: says more than the code proves.
  - **Reference**: background only.

## 1. Source of truth (ranked)

1. `docs/competition/OFFICIAL_PROBLEM_STATEMENTS.md`: **Authoritative.** The only official text in the repo: Track 1 rules, the README rule, demo requirements, the 2026-12-07 deadline, and the $20 credit offer.
2. `CLAUDE.md`: **Authoritative for working rules** (zero spend, fictional data, evidence levels, the SIE cache incident). **Partly outdated** (see §3, D1).
3. `docs/implementation/*` (this audit): current status and the plan.
4. Everything else is input material, not truth.

## 2. `docs/` (Daava planning set)

| File | Lines | Purpose | Status | Issues found |
|---|---|---|---|---|
| `PROJECT_DECISION.md` | 131 | Why Track 1 / Daava; compliance matrix; 5 demo cases; competitors | Current as a decision; **overclaims** in parts | Quotes an organizer sentence about examples ("compared directly…") that is **not** in the saved official text: unsourced. Demo values (₹1,200, "biscuit", 0.88 confidence, margin 0.10) conflict with the dossier. Competitors named (Enable, Flintfox) with no URLs. |
| `ARCHITECTURE.md` | 135 | Mermaid architecture, rules, directory tree | **Outdated / inconsistent** | Uses bge-reranker-v2-m3, gliner_multi-v2.1, PaddleOCR-VL and PostgreSQL, none of which are elsewhere in the plan or the cache. Abstention margin is 0.15 (vs 0.10). R-104 adds "applicable GST" generically. The directory tree lists `starter_kit/agent.py`, `starter_kit/sie.py` and a Next.js app, none of which exist. |
| `REQUIREMENTS_TRACEABILITY.md` | 36 | REQ-01…13 and DEMO-01…05 mapping | **Overclaims** | All 13 rows say **"Ready"**, but every target file and test listed is missing (verified). The status line reads "Ready for Execution". |
| `RISK_REGISTER.md` | 18 | 7 risks | **Outdated** | RSK-07 cites `starter_kit/config.py` with `SIE_BUDGET_USD=20`. The real file is `starter_kit/kit/config.py` and the default is 0. It does not list the biggest real risks: local SIE never served a model, and there is no free guard model. |
| `DEMO_SCRIPT.md` | 65 | 3-minute script | Current as a draft; **overclaims** | States "$0.03 per claim" with no measurement. |
| `EVALUATION_PLAN.md` | 38 | Metrics and targets | **Fabricated baselines** | Lists "baseline" values (0.68, 0.34, 0.62, 0.20, 0.81, 0.45, $0.35+) with no script or dataset. The planned datasets (10 circulars, 25 audio, 50 invoices, 15 edge cases) do not exist. |
| `DAAVA_MASTER_IMPLEMENTATION_PLAN.md` | 325 | Earlier 80-task plan, Milestones 0–8 | **Superseded** by `TASK_BACKLOG.md` | Tasks 1–3 done. Plans an OpenAI SDK planner via SIE `/v1` with Qwen3.5-4B (4B models are skipped locally; Serverless is paid), Next.js, Qwen3-Reranker-4B, GLM-OCR and Qwen3Guard-Gen-4B (all paid Serverless). Demo total is ₹1,040. |
| `DAAVA_WINNING_STRATEGY.md` | 113 | Positioning and competitor table | Reference; **overclaims** | The model matrix is labelled "Verified" with no execution evidence. Market statistics ("15–30% rejected", "1.5–3% of turnover") have no sources. |
| `DAAVA_COMPREHENSIVE_RESEARCH_DOSSIER.md` | 433 | Deep research: SIE models and prices, Kapso facts, scenarios | Reference (D-level) | SDK snippets use wrong signatures (`extract(model=, data=)`, `encode(..., return_sparse=True)`). The guard snippet uses a substring test that lets "Controversial" through. Its scenarios conflict with PROJECT_DECISION. Its Kapso facts (HMAC hex, 5-minute media expiry, 24 h window, 131047) agree with `research/iteration_2/kapso` and are useful. |
| `ANTIGRAVITY_HANDOFF.md` | 48 | Session handoff after Task 3 | Current | The counts it claims (5 + 29 tests) were re-verified as E on 2026-11-30. |
| `competition/OFFICIAL_PROBLEM_STATEMENTS.md` | 79 | Official text | **Authoritative** | Its provenance (how it was saved, and from which URL) is not recorded in the file. Add a source line (DAAVA-006). |

Also present: `docs/architecture/` and `docs/evals/`, both empty.

## 3. Root and kit docs

| File | Status | Issues |
|---|---|---|
| `CLAUDE.md` | Authoritative rules, **partly outdated** | **D1:** says briefs arrive 2026-12-05 and "Don't start the app before `research/december_5/DECISION.md` exists". The briefs are already saved in `docs/competition/`, the deadline is 2026-12-07, the decision lives in `docs/PROJECT_DECISION.md`, and `research/december_5/` does not exist. Updating CLAUDE.md is the user's call (DECISION-05). |
| `starter_kit/README.md` | Current | Says SIE local results are in `02_SIE_EXPERIMENT_RESULTS.md`, but that file was last updated before the local runs and still says "No SIE model has been called". The local run (224322) was also BLOCKED. |
| `starter_kit/PLUG_IN_THE_PS.md` | Current | It is a good integration guide for Daava. It assumes `research/december_5/DECISION.md` (see D1). |
| `apps/daava/data/README.md` | Current | Policy only; no data yet. |

## 4. `research/` (input material; iteration 1 and 2 must not be modified)

| Folder | Files | Purpose | Status for Daava |
|---|---|---|---|
| `research/*.md` (00–02) | 3 | Iteration-1 brief, intelligence, rules uncertainty | Reference; pre-brief. |
| `research/ideation/` | 5 | 32 ideas, top-10, judge sim, ranking | Reference; superseded by PROJECT_DECISION. |
| `research/market/` | 4 | India problems, competitors, sources (2026-11-17) | Reference; `04_RESEARCH_SOURCES.md` has URLs that DAAVA-077 can reuse. |
| `research/decision/` | 4 | Provisional pre-Dec-5 recommendation | **Outdated** (pre-brief). |
| `research/cookbook/` | 4 | Superlinked cookbook inventory and overlap | Reference; use for the "don't reproduce a cookbook project" check. |
| `research/superlinked/` | 11 | SIE architecture, encode/score/extract/generate, catalogue, SDK, ops | Reference (D). `11_TECHNICAL_REFERENCE.md` holds the correct SDK shapes; use it rather than the dossier snippets. |
| `research/iteration_2/` | 24 | Requirements register, Kapso audit, SIE validation plan, competitors, ideas | Reference; **do not modify**. The Kapso files are the best Kapso source. |
| `research/pre_december_5/` 00–14 | 15 | Readiness, experiment plan and results, capability matrix, protocols, open questions, source register | `02` and `00` are **outdated** (they predate the local-server runs). `03` capability matrix is still correct that every model row is D. `12_SOURCE_REGISTER.md` is where new sources go. `13` is a draft message that has not been sent. |
| `research/pre_december_5/drill/` | 4 | Mock-brief drill (fictional) | Reference; procedure rehearsal only. |
| `research/pre_december_5/experiments/` | 3 md + code | Baselines, SIE runner, recording protocol | Code is reusable. The recording protocol applies to DAAVA-020. |
| `research/_sources/` | 100 | Saved vendor docs | Reference. Contains placeholder keys only (see SECURITY_AUDIT). |

## 5. Contradictions to resolve (owner → task)

| # | Topic | Values in conflict | Resolution |
|---|---|---|---|
| X1 | Demo claim total | ₹1,200 (PROJECT_DECISION, TRACEABILITY) vs ₹1,040 (master plan, dossier) | DEMO_CASES_SPEC (DAAVA-007), team sign-off |
| X2 | Ambiguous-case product | "biscuit" vs "Maggi" (a real brand; prefer fictional) | DAAVA-007 |
| X3 | Abstention margin | 0.10 vs 0.15; threshold 0.75 untested | Calibrate on dev split (DAAVA-051) |
| X4 | Reranker | bge-reranker-v2-m3 vs Qwen3-Reranker-4B vs 0.6B (only 0.6B is cached) | 0.6B; keep only if ablation wins (035, 073) |
| X5 | Extraction model | gliner_multi-v2.1 vs gliner2-large-v1 (neither cached) | DAAVA-031 (download needs approval) |
| X6 | Database | PostgreSQL vs SQLite | SQLite (DAAVA-015) |
| X7 | Frontend | Next.js vs single-file UI | DECISION-04 (DAAVA-066) |
| X8 | Guard | Qwen3Guard (paid Serverless) vs nothing free tested | DECISION-02 (DAAVA-036) |
| X9 | Budget | Zero spend (user, CLAUDE.md) vs "$20 unless more is granted" (audit prompt) vs RSK-07 "20" | Zero spend governs until the user says otherwise (DECISION-01) |
| X10 | GST in rules | ARCHITECTURE R-104 vs brief | RULES_SPEC (DAAVA-008) |
| X11 | Decision gate | CLAUDE.md requires `research/december_5/DECISION.md`; the decision is in `docs/PROJECT_DECISION.md` | DECISION-05 |

## 6. Unsupported numbers (do not reuse without measurement)

- EVALUATION_PLAN "baselines" (all of them).
- DEMO_SCRIPT "$0.03 per claim".
- PROJECT_DECISION "0.88 confidence" for the voice case. This is a scenario target, not a measurement.
- WINNING_STRATEGY market percentages.
- Model prices and latencies in the dossier: D-level catalogue figures, irrelevant under zero spend.

The only measured numbers in the repo:
- The deterministic baselines in `research/pre_december_5/02` (BM25 NDCG@5 0.716 on 36 fictional docs; regex+checksum PII F1 0.959 on 48 lines). These come from a *different, fictional task* and do not transfer to Daava.
- The test counts (29, 5).
