# Task dependencies

Generated from the same table as TASK_BACKLOG.md. Checked by the generator: all 80 ids unique, every dependency exists, no cycles, and no task is scheduled before a task it depends on.

## Critical path (longest chain by estimated hours)

DAAVA-001 → DAAVA-003 → DAAVA-009 → DAAVA-011 → DAAVA-016 → DAAVA-017 → DAAVA-019 → DAAVA-045 → DAAVA-047 → DAAVA-050 → DAAVA-053 → DAAVA-054 → DAAVA-056 → DAAVA-057 → DAAVA-075 → DAAVA-076 → DAAVA-077 → DAAVA-080

Length: **32.5 h** of strictly sequential work. Anything on this chain that slips moves the deadline; everything else has slack.

Critical blockers outside the chain but gating Musts: **DAAVA-030** (local SIE must serve, else REQ-01 fails), **DAAVA-036** (guard-model decision, else REQ-11 fails), **DAAVA-031** (model download approval).

## Dependency matrix

| Task | Day | Depends on | Unblocks |
|---|---|---|---|
| DAAVA-001 | 1 | — | DAAVA-002, DAAVA-003 |
| DAAVA-002 | 1 | DAAVA-001 | — |
| DAAVA-003 | 1 | DAAVA-001 | DAAVA-004, DAAVA-009, DAAVA-032 |
| DAAVA-004 | 1 | DAAVA-003 | DAAVA-005 |
| DAAVA-005 | 1 | DAAVA-004 | — |
| DAAVA-006 | 1 | — | DAAVA-007 |
| DAAVA-007 | 1 | DAAVA-006 | DAAVA-008, DAAVA-075 |
| DAAVA-008 | 1 | DAAVA-007 | DAAVA-022, DAAVA-023 |
| DAAVA-009 | 1 | DAAVA-003 | DAAVA-010, DAAVA-011, DAAVA-013 |
| DAAVA-010 | 1 | DAAVA-009 | DAAVA-012, DAAVA-017 |
| DAAVA-011 | 1 | DAAVA-009 | DAAVA-012, DAAVA-016, DAAVA-018, DAAVA-043 |
| DAAVA-012 | 1 | DAAVA-010, DAAVA-011 | DAAVA-014, DAAVA-015, DAAVA-022, DAAVA-023, DAAVA-040 |
| DAAVA-013 | 2 | DAAVA-009 | DAAVA-015, DAAVA-037, DAAVA-038, DAAVA-059 |
| DAAVA-014 | 1 | DAAVA-012 | DAAVA-058 |
| DAAVA-015 | 2 | DAAVA-012, DAAVA-013 | DAAVA-024, DAAVA-056, DAAVA-063, DAAVA-065 |
| DAAVA-016 | 1 | DAAVA-011 | DAAVA-017, DAAVA-018, DAAVA-019, DAAVA-021, DAAVA-034 |
| DAAVA-017 | 1 | DAAVA-010, DAAVA-016 | DAAVA-018, DAAVA-019, DAAVA-021, DAAVA-044 |
| DAAVA-018 | 1 | DAAVA-011, DAAVA-016, DAAVA-017 | DAAVA-021 |
| DAAVA-019 | 2 | DAAVA-016, DAAVA-017 | DAAVA-020, DAAVA-021, DAAVA-045 |
| DAAVA-020 | 4 | DAAVA-019 | DAAVA-041 |
| DAAVA-021 | 2 | DAAVA-016, DAAVA-017, DAAVA-018, DAAVA-019 | DAAVA-051, DAAVA-071 |
| DAAVA-022 | 1 | DAAVA-008, DAAVA-012 | DAAVA-024, DAAVA-025, DAAVA-027 |
| DAAVA-023 | 1 | DAAVA-008, DAAVA-012 | DAAVA-027 |
| DAAVA-024 | 3 | DAAVA-015, DAAVA-022 | DAAVA-026 |
| DAAVA-025 | 3 | DAAVA-022 | — |
| DAAVA-026 | 3 | DAAVA-024 | — |
| DAAVA-027 | 1 | DAAVA-022, DAAVA-023 | DAAVA-028, DAAVA-029, DAAVA-053, DAAVA-058 |
| DAAVA-028 | 3 | DAAVA-027 | DAAVA-056, DAAVA-063 |
| DAAVA-029 | 1 | DAAVA-027 | DAAVA-056, DAAVA-058, DAAVA-059 |
| DAAVA-030 | 1 | — | DAAVA-031, DAAVA-032 |
| DAAVA-031 | 2 | DAAVA-030 | DAAVA-044 |
| DAAVA-032 | 2 | DAAVA-003, DAAVA-030 | DAAVA-033, DAAVA-034, DAAVA-041, DAAVA-044, DAAVA-045 |
| DAAVA-033 | 2 | DAAVA-032 | — |
| DAAVA-034 | 2 | DAAVA-016, DAAVA-032 | DAAVA-035, DAAVA-047, DAAVA-048 |
| DAAVA-035 | 2 | DAAVA-034 | DAAVA-052 |
| DAAVA-036 | 1 | — | DAAVA-037 |
| DAAVA-037 | 4 | DAAVA-013, DAAVA-036 | DAAVA-061 |
| DAAVA-038 | 2 | DAAVA-013 | DAAVA-039, DAAVA-041, DAAVA-042, DAAVA-060 |
| DAAVA-039 | 2 | DAAVA-038 | DAAVA-045 |
| DAAVA-040 | 1 | DAAVA-012 | DAAVA-044 |
| DAAVA-041 | 4 | DAAVA-020, DAAVA-032, DAAVA-038 | DAAVA-062 |
| DAAVA-042 | 5 | DAAVA-038 | — |
| DAAVA-043 | 1 | DAAVA-011 | — |
| DAAVA-044 | 2 | DAAVA-017, DAAVA-031, DAAVA-032, DAAVA-040 | DAAVA-046, DAAVA-049, DAAVA-053 |
| DAAVA-045 | 2 | DAAVA-019, DAAVA-032, DAAVA-039 | DAAVA-046, DAAVA-047, DAAVA-053 |
| DAAVA-046 | 2 | DAAVA-044, DAAVA-045 | — |
| DAAVA-047 | 2 | DAAVA-034, DAAVA-045 | DAAVA-049, DAAVA-050, DAAVA-052, DAAVA-053 |
| DAAVA-048 | 3 | DAAVA-034 | — |
| DAAVA-049 | 3 | DAAVA-044, DAAVA-047 | — |
| DAAVA-050 | 3 | DAAVA-047 | DAAVA-051, DAAVA-053, DAAVA-057 |
| DAAVA-051 | 3 | DAAVA-021, DAAVA-050 | — |
| DAAVA-052 | 6 | DAAVA-035, DAAVA-047, DAAVA-071 | DAAVA-073 |
| DAAVA-053 | 3 | DAAVA-027, DAAVA-044, DAAVA-045, DAAVA-047, DAAVA-050 | DAAVA-054, DAAVA-055 |
| DAAVA-054 | 3 | DAAVA-053 | DAAVA-056 |
| DAAVA-055 | 3 | DAAVA-053 | DAAVA-056 |
| DAAVA-056 | 3 | DAAVA-015, DAAVA-028, DAAVA-029, DAAVA-054, DAAVA-055 | DAAVA-057, DAAVA-064, DAAVA-065, DAAVA-071, DAAVA-075 |
| DAAVA-057 | 4 | DAAVA-050, DAAVA-056, DAAVA-059 | DAAVA-075 |
| DAAVA-058 | 1 | DAAVA-014, DAAVA-027, DAAVA-029 | — |
| DAAVA-059 | 4 | DAAVA-013, DAAVA-029 | DAAVA-057, DAAVA-075 |
| DAAVA-060 | 4 | DAAVA-038, DAAVA-064 | DAAVA-062, DAAVA-079 |
| DAAVA-061 | 4 | DAAVA-037, DAAVA-063 | DAAVA-079 |
| DAAVA-062 | 5 | DAAVA-041, DAAVA-060 | — |
| DAAVA-063 | 3 | DAAVA-015, DAAVA-028 | DAAVA-061, DAAVA-064, DAAVA-068, DAAVA-075 |
| DAAVA-064 | 4 | DAAVA-056, DAAVA-063 | DAAVA-060, DAAVA-067, DAAVA-070, DAAVA-079 |
| DAAVA-065 | 4 | DAAVA-015, DAAVA-056 | DAAVA-069 |
| DAAVA-066 | 1 | — | DAAVA-067 |
| DAAVA-067 | 5 | DAAVA-064, DAAVA-066 | DAAVA-068, DAAVA-069 |
| DAAVA-068 | 5 | DAAVA-063, DAAVA-067 | — |
| DAAVA-069 | 5 | DAAVA-065, DAAVA-067 | — |
| DAAVA-070 | 5 | DAAVA-064 | DAAVA-078 |
| DAAVA-071 | 6 | DAAVA-021, DAAVA-056 | DAAVA-052, DAAVA-072 |
| DAAVA-072 | 6 | DAAVA-071 | DAAVA-073, DAAVA-074, DAAVA-076, DAAVA-080 |
| DAAVA-073 | 6 | DAAVA-052, DAAVA-072 | — |
| DAAVA-074 | 6 | DAAVA-072 | — |
| DAAVA-075 | 6 | DAAVA-007, DAAVA-056, DAAVA-057, DAAVA-059, DAAVA-063 | DAAVA-076, DAAVA-078 |
| DAAVA-076 | 7 | DAAVA-072, DAAVA-075 | DAAVA-077, DAAVA-080 |
| DAAVA-077 | 7 | DAAVA-076 | DAAVA-080 |
| DAAVA-078 | 7 | DAAVA-070, DAAVA-075 | DAAVA-080 |
| DAAVA-079 | 5 | DAAVA-060, DAAVA-061, DAAVA-064 | DAAVA-080 |
| DAAVA-080 | 7 | DAAVA-072, DAAVA-076, DAAVA-077, DAAVA-078, DAAVA-079 | — |

## Graph (Mermaid)

Colour = planned day.

```mermaid
flowchart LR
  subgraph Day1[Day 1]
    T001["001 Make config zero-spend and local b"]
    T002["002 Track a safe `.env.example`"]
    T003["003 Create the Daava Python project"]
    T004["004 One-command check script"]
    T005["005 Secret scanner for the working tre"]
    T006["006 Mark overclaims and fabricated num"]
    T007["007 Freeze one canonical set of five d"]
    T008["008 Write the scheme rules specificati"]
    T009["009 Money and quantity value types"]
    T010["010 Scheme model"]
    T011["011 ERP master and ledger models"]
    T012["012 Claim, evidence and status state m"]
    T014["014 Export JSON Schemas for the dossie"]
    T016["016 Synthetic SKU catalogue with multi"]
    T017["017 Synthetic scheme circulars (PDF) w"]
    T018["018 Synthetic ERP ledger and invoices "]
    T022["022 Rule R-101: scheme validity window"]
    T023["023 Rule R-102: slab entitlement compu"]
    T027["027 Entitlement calculator (rule orche"]
    T029["029 Deterministic explanation builder"]
    T030["030 Bring local SIE up with cached mod"]
    T036["036 Decide the guard model under zero "]
    T040["040 PDF ingestion with page and span e"]
    T043["043 ERP / ledger CSV ingestion"]
    T058["058 Claim dossier builder"]
    T066["066 Decide UI stack (DECISION-04)"]
  end
  subgraph Day2[Day 2]
    T013["013 Inbound and outbound message model"]
    T015["015 SQLite store with append-only audi"]
    T019["019 Synthetic WhatsApp text messages ("]
    T021["021 Dataset manifest and held-out spli"]
    T031["031 Obtain a local extraction model"]
    T032["032 Daava SIE client wrapper"]
    T033["033 SIE contract tests (fake + opt-in "]
    T034["034 Catalogue index: BM25 + bge-m3 den"]
    T035["035 Reranker stage (Qwen3-Reranker-0.6"]
    T038["038 Ingestion router"]
    T039["039 Text normaliser: script, numbers, "]
    T044["044 Scheme-circular field extraction"]
    T045["045 Claim-message field extraction"]
    T046["046 Extraction verifier"]
    T047["047 SKU matcher with confidence"]
  end
  subgraph Day3[Day 3]
    T024["024 Rule R-103: duplicate claim detect"]
    T025["025 Rule R-104: SKU / region / party e"]
    T026["026 Rule R-105: ledger reconciliation"]
    T028["028 Rule R-106: human-approval policy"]
    T048["048 Party / retailer matcher"]
    T049["049 Scheme resolver"]
    T050["050 Abstention policy"]
    T051["051 Calibrate thresholds on the dev sp"]
    T053["053 Register Daava tools"]
    T054["054 Planner: local Ollama + scripted f"]
    T055["055 Agent verifiers"]
    T056["056 Claim pipeline orchestration"]
    T063["063 Approval gate integration"]
  end
  subgraph Day4[Day 4]
    T020["020 Voice-note fixtures"]
    T037["037 Outbound guard (fail-closed)"]
    T041["041 Voice ingestion via local SIE Whis"]
    T057["057 Clarification loop"]
    T059["059 Reply in the sender's language"]
    T060["060 Kapso webhook receiver (mock-first"]
    T061["061 Outbound sender with dry-run defau"]
    T064["064 FastAPI application"]
    T065["065 Trace and audit export"]
  end
  subgraph Day5[Day 5]
    T042["042 Photo / scanned-document ingestion"]
    T062["062 Kapso media handling (mock)"]
    T067["067 Claims inbox and dossier view"]
    T068["068 Approval console"]
    T069["069 Trace timeline view"]
    T070["070 Demo control panel and reset"]
    T079["079 Security hardening pass"]
  end
  subgraph Day6[Day 6]
    T052["052 Matching baseline vs model ablatio"]
    T071["071 Evaluation harness"]
    T072["072 Run end-to-end evaluation and reco"]
    T073["073 Ablation report: with vs without e"]
    T074["074 Latency and cold-start measurement"]
    T075["075 Five demo-case fixtures and end-to"]
  end
  subgraph Day7[Day 7]
    T076["076 README with the mandatory four lin"]
    T077["077 What already exists competitor s"]
    T078["078 Recorded demo fallback"]
    T080["080 Submission verification"]
  end
  T001 --> T002
  T001 --> T003
  T003 --> T004
  T004 --> T005
  T006 --> T007
  T007 --> T008
  T003 --> T009
  T009 --> T010
  T009 --> T011
  T010 --> T012
  T011 --> T012
  T009 --> T013
  T012 --> T014
  T012 --> T015
  T013 --> T015
  T011 --> T016
  T010 --> T017
  T016 --> T017
  T011 --> T018
  T016 --> T018
  T017 --> T018
  T016 --> T019
  T017 --> T019
  T019 --> T020
  T016 --> T021
  T017 --> T021
  T018 --> T021
  T019 --> T021
  T008 --> T022
  T012 --> T022
  T008 --> T023
  T012 --> T023
  T015 --> T024
  T022 --> T024
  T022 --> T025
  T024 --> T026
  T022 --> T027
  T023 --> T027
  T027 --> T028
  T027 --> T029
  T030 --> T031
  T003 --> T032
  T030 --> T032
  T032 --> T033
  T016 --> T034
  T032 --> T034
  T034 --> T035
  T013 --> T037
  T036 --> T037
  T013 --> T038
  T038 --> T039
  T012 --> T040
  T020 --> T041
  T032 --> T041
  T038 --> T041
  T038 --> T042
  T011 --> T043
  T017 --> T044
  T031 --> T044
  T032 --> T044
  T040 --> T044
  T019 --> T045
  T032 --> T045
  T039 --> T045
  T044 --> T046
  T045 --> T046
  T034 --> T047
  T045 --> T047
  T034 --> T048
  T044 --> T049
  T047 --> T049
  T047 --> T050
  T021 --> T051
  T050 --> T051
  T035 --> T052
  T047 --> T052
  T071 --> T052
  T027 --> T053
  T044 --> T053
  T045 --> T053
  T047 --> T053
  T050 --> T053
  T053 --> T054
  T053 --> T055
  T015 --> T056
  T028 --> T056
  T029 --> T056
  T054 --> T056
  T055 --> T056
  T050 --> T057
  T056 --> T057
  T059 --> T057
  T014 --> T058
  T027 --> T058
  T029 --> T058
  T013 --> T059
  T029 --> T059
  T038 --> T060
  T064 --> T060
  T037 --> T061
  T063 --> T061
  T041 --> T062
  T060 --> T062
  T015 --> T063
  T028 --> T063
  T056 --> T064
  T063 --> T064
  T015 --> T065
  T056 --> T065
  T064 --> T067
  T066 --> T067
  T063 --> T068
  T067 --> T068
  T065 --> T069
  T067 --> T069
  T064 --> T070
  T021 --> T071
  T056 --> T071
  T071 --> T072
  T052 --> T073
  T072 --> T073
  T072 --> T074
  T007 --> T075
  T056 --> T075
  T057 --> T075
  T059 --> T075
  T063 --> T075
  T072 --> T076
  T075 --> T076
  T076 --> T077
  T070 --> T078
  T075 --> T078
  T060 --> T079
  T061 --> T079
  T064 --> T079
  T072 --> T080
  T076 --> T080
  T077 --> T080
  T078 --> T080
  T079 --> T080
  classDef crit fill:#fde2e2,stroke:#c0392b,stroke-width:2px
  class T001,T003,T009,T011,T016,T017,T019,T045,T047,T050,T053,T054,T056,T057,T075,T076,T077,T080 crit
```

## MoSCoW

- **Must (71, 110 h):** 001, 002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012, 013, 014, 015, 016, 017, 018, 019, 020, 021, 022, 023, 024, 025, 026, 027, 028, 029, 030, 031, 032, 033, 034, 036, 037, 038, 039, 040, 041, 043, 044, 045, 046, 047, 048, 049, 050, 052, 053, 054, 055, 056, 057, 058, 059, 063, 064, 065, 066, 067, 068, 071, 072, 073, 075, 076, 077, 078, 079, 080
- **Should (7, 10 h):** 035, 051, 060, 061, 069, 070, 074
- **Could (2, 3 h):** 042, 062
- **Won't (this submission):** live production WhatsApp number; Serverless-only models (GLM-OCR, Hy-MT2, GLiNER2.5-Decide, Qwen3Guard) unless DECISION-01 changes; direct Tally/ERP connectors; payment execution; multi-tenant auth.
