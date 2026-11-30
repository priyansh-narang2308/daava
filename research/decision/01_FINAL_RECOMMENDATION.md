# Final Recommendation (provisional, pre-Dec 5)

**Recommend: Track 1 — "Hisaab" (working name), a B2B commitment-ledger agent for Indian SMB suppliers.**
**Backup: Track 2 — "CI Failure Detective".**
Confidence: **medium**, conditional on the Hinglish test (below) and the Dec 5 problem statements.

## Why
1. Highest score under our framework (83.5) and under every sensitivity weighting except feasibility-heavy, where it ties (ideation/04).
2. Matches all five Track 1 preview keywords: relationship-driven deals, credit terms, WhatsApp/phone follow-ups, multilingual documents, manual workflows.
3. SIE does essential work: speech, OCR, decisions, typed extraction, linking, reranking, PII and guard (6–8 models). This answers "use SIE meaningfully".
4. Genuine agent: it handles contradictory evidence, questions, multi-step plans and re-planning, with an outcome code can check (the balances).
5. Original: the cookbook has no India, Hindi, WhatsApp, credit-terms or reconciliation-of-commitments recipe; we borrow and credit its patterns.
6. Strong evidence of the problem: ₹7.34–8.1 lakh cr delayed payments; 43B(h).

## Architecture
```mermaid
flowchart LR
  subgraph Inputs
    W[WhatsApp export .txt]
    V[Voice notes .opus]
    P[Challan / invoice photos]
    L[Ledger CSV / Tally export]
  end
  subgraph SIE["SIE (Serverless)"]
    ASR[whisper-large-v3-turbo]
    OCR[LightOnOCR-3 / GLM-OCR]
    DEC[GLiNER2.5-Decide<br/>message type, abstain]
    EXT[gliner2 schema<br/>amount, date, qty, rate, ref]
    EMB[bge-m3 dense+sparse<br/>link to invoices]
    RR[bge-reranker-v2-m3<br/>evidence ranking]
    PII[pii-redact]
    G[Qwen3Guard]
    GEN[Qwen3.8-27B<br/>Hinglish drafts]
  end
  subgraph Core["Python core (deterministic)"]
    F[(Facts store SQLite<br/>source-anchored)]
    R[Reconciler<br/>new / same / different]
    C[Ledger math, ageing,<br/>43B(h)/MSMED clocks]
    PR[Promise tracker]
  end
  A[Claude agent<br/>investigate conflicts, ask owner,<br/>plan follow-ups]
  UI[Owner UI: balances, evidence drawer,<br/>questions, drafts, approvals]
  W & V & P --> ASR & OCR --> PII --> DEC --> EXT --> F
  L --> F
  F --> EMB --> R --> C
  R -- conflicts --> A
  A -- tools --> RR & F & C
  A --> GEN --> G --> UI
  UI -- answers / approvals --> A
  PR --> A
```

## Agent tools (Claude tool-use)
`list_conflicts()`, `get_evidence(fact_id)` (rerank over messages and documents), `ask_owner(question, options)`, `set_fact(fact_id, value, evidence)`, `compute_balance(buyer)`, `plan_followups(buyer)`, `draft_message(buyer, intent, tone)` (SIE Qwen3.8, falling back to Claude), `guard(text)`, `schedule_check(promise_id, date)`. All arguments are validated with JSON schema, and side effects go through `guard` + owner approval (cookbook P8).

## MVP scope (must)
- Ingest one WhatsApp export + voice notes + photos + ledger CSV per buyer.
- Per-message pipeline with abstention to "question" bucket.
- Facts with source anchors (message line, audio timestamp, image region/text).
- Reconcile vs ledger; balance split into undisputed / disputed / unexplained.
- Agent investigates ≥3 conflict types: price change, short delivery, payment claimed but not received.
- Follow-up drafts in Hinglish/English with approval; promise tracking with simulated time.
- Eval harness + honest metrics page; SIE telemetry (model, ms, credits).

## Should / could
- Should: ITC-at-risk tab (T1-02), 43B(h) clock for the buyer view, ODR evidence pack export.
- Could: MCP server so Claude Desktop can query the ledger; Hindi Devanagari docs; voice-call script suggestions.
- Won't: real WhatsApp Business API sending, Tally live sync, payments.

## User journey
1. The owner exports a buyer chat from WhatsApp, drops it plus the ledger CSV into Hisaab.
2. Within about a minute they see each buyer: ledger balance vs evidence balance, with disputes explained.
3. They answer 2–3 questions the agent can't resolve ("Did you agree to ₹405?").
4. They review a ranked follow-up list with drafts, edit and approve, then copy/send via WhatsApp.
5. Hisaab tracks promises and nudges again when one is broken. It escalates only with approval.

## 7-day plan (Dec 5–11)
| Day | Goal | Exit check |
|---|---|---|
| 0 (Dec 5) | Read the official statements; apply pivot playbook; SIE key; run the **language test** (20 clips, 150 lines) | Go/No-go |
| 1 | Synthetic data generator (3 relationships, ≈300 msgs, voice, photos) + gold labels; SIE wrapper with telemetry & cache | Data + wrapper |
| 2 | Per-message pipeline (ASR/OCR → PII → Decide → schema → facts) + eval | Stage metrics |
| 3 | Linking + reconciler + ledger math | Balances correct on gold |
| 4 | Claude agent loop + tools + questions | 3 conflict types resolved |
| 5 | Follow-up planner, drafts, guard, promise tracker | End-to-end demo path |
| 6 | UI polish, metrics page, README (cookbook style), cached mode | Dry-run x3 |
| 7 (Dec 11) | Buffer, video, submission | Submitted |

## Live demo
See ideation/05 §A.

## Kill / pivot criteria
- Language test fails (numeric-entity accuracy < 70% or decision accuracy-when-confident < 75%, even after windowing / Hindi→English MT / a 100-row fine-tune) → switch to CI Failure Detective (Track 2), or run Hisaab with English-dominant chats and be explicit about it.
- Dec 5 statements exclude this problem space → decision/03.
