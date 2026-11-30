# Dec 5 drill workbook: protocol 08 on a FICTIONAL brief (2026-11-19)

⚠ Everything here comes from `raw/MOCK_BRIEF.md`, which we wrote ourselves. It is not a prediction, and none of these shapes is a pre-selected project. The purpose is to rehearse the procedure and find friction.

## Step 0: Snapshot
`raw/MOCK_BRIEF.md` was saved with its retrieval time. In the real event, also save screenshots and the URL.

## Step 1: Intake (condensed; real event = one `06` file per statement)
| PS | MUSTs (quoted) | Capabilities → `09` module | SIE rule | Data available |
|---|---|---|---|---|
| T1-A | "Must work with mixed Hindi/English input"; "human approval step before any order is sent" | ASR, extract, classify, state | none stated | none; synthesise threads |
| T1-B | "Must not expose patient identifiers outside the clinic" | OCR, extract, PII, form-fill | none stated | none; medical scans are hard to synthesise credibly |
| T2-A | "Must use Superlinked SIE for retrieval and at least one other SIE capability" | embed, rerank, classify, cluster | **MUST** (retrieval + 1) | logs and runbooks are easy to synthesise |

GLOBAL_RULES: pick one statement; mock data allowed; video ≤ 3 min plus repo.

## Step 2: Decomposition (actor → decisions → actions → perception → verification → data)
**T1-A.** Owner and suppliers via WhatsApp.
- D1: what quantity/price/date was agreed across text and voice (failure = wrong stock).
- D2: reorder or not (failure = stock-out or over-stock).
- Actions: draft PO and send after approval (mock).
- Perception: ASR (U), extract (D; gliner2 local run pending), classify (U), embed for thread linking (local R1 pending).
- Verify: quantity × rate = total; dates resolve; IDs pass checksums (`kit/india.py`, E).
- Data: synthetic threads plus team-recorded voice (consent protocol exists).

**T1-B.** Clinic staff.
- D1: which form fields are missing.
- Actions: fill the form and track status (mock insurer).
- Perception: OCR (GLM-OCR Serverless-only, U), extract, PII (regex+checksum E; pii-redact U).
- Verify: required-field completeness.
- Data: credible scanned medical documents are **not obtainable** in 2 days.

**T2-A.** On-call engineer.
- D1: which alerts are the same incident.
- D2: which runbook step applies.
- D3: first action.
- Perception: embed (U → local R1), rerank (U → local R2), classify severity (U).
- Verify: the action must quote an existing runbook step; grouping is checked against seeded ground truth.
- Data: synthetic alerts, logs and runbooks with labels.

## Step 3: Shapes (decomposition first, prior candidates second)
T1-A: **A1** reorder copilot, **A2** supplier-message reconciler, **A3** reorder forecaster.
T1-B: **B1** pre-auth form filler, **B2** missing-document chaser.
T2-A: **C1** alert grouper + runbook RAG with a cited first action, **C2** postmortem writer, **C3** runbook-gap detector.
That is 8 shapes (the cap).

Prior candidates checked after this point: A2 overlaps iteration-2 "Sauda/Milaan" ideas (thread reconstruction). It entered **because** it maps to D1, not because it scored well before. ✔ The procedure held.

## Step 4: Hard-constraint elimination
| Shape | Failed gate | Reason |
|---|---|---|
| A3 | Data | needs sales history we cannot get or credibly fake in 2 days |
| B1, B2 | Data | credible scanned medical documents are not obtainable; OCR is U and Serverless-only |
| C2 | Originality | an LLM summary with nothing verifiable is a "basic LLM wrapper" |
| A1 | passes (weak) | — |
| A2, C1, C3 | pass | A2's ASR is U but testable on Day 1 if teammates record (Evidence gate is conditional) |

## Step 5: Scoring (fictional rubric; `python3 score_official.py drill/scores.json`)
See `scores_output.md`. A2 scores 80.0 and C1 scores 79.0, inside the 5% tie band. The tie-breaks (evidence E, demo clarity, skill fit) are **all equal**. Sensitivity check: C1 wins if Innovation drops 10 points or SIE gains 10. So the decision goes to Step 6.

## Step 6: Judge simulation (top 2)
| Judge | A2 objection | Fixable? | C1 objection | Fixable? |
|---|---|---|---|---|
| Superlinked engineer | Is ASR quality on Hinglish real? X1 has not been run. | Only with team recordings, so it is a risk | BM25 baseline exists; must show NDCG lift and cost | ✔ eval harness |
| Domain expert | Would a retailer trust auto-reconciled quantities? | ✔ provenance per field plus approval gate | Real alert storms are noisier than synthetic ones | partly: add noise injection |
| Product judge | Value visible in 30 s? | ✔ before/after table | ✔ 40 alerts → 3 incidents | — |
Unfixable risks: A2 has 1 (ASR quality unproven). C1 has 0 hard and 1 partial.
**Drill decision: C1.** The deciding reason is evidence, not preference: every C1 perception job can be measured locally today, while A2's core voice job depends on recordings we don't have.

## Step 7: Decision → kit mapping (the starter kit stress test)
| C1 requirement | Kit element | Exists? |
|---|---|---|
| retrieval over runbooks | `kit/retrieval.HybridIndex` | ✔ |
| ≥ 1 other SIE capability | `P.classify` (severity), `P.rerank` | ✔ |
| group related alerts | embedding clustering | ✘ **gap, added `kit/retrieval.cluster`** |
| "first action" with human sign-off | approval gate | ✘ **gap, added `kit/approvals.py`** (also needed by T1-A's MUST) |
| action cites a real runbook step | verifier `fn(trace)` | ✔ pattern in `examples/kb_agent.cites_real_docs` |
| mock alert/log source with failures | `kit/mocks.MockAPI` | ✔ |
| eval: grouping purity, NDCG vs BM25 | `kit/evals` | ✔ metrics; purity metric added with `cluster` |
| demo timeline | `app/` | ✔ unchanged |
