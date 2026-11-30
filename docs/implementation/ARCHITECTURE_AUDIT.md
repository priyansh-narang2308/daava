# Architecture audit and target architecture

- **Audited:** 2026-11-30.
- **Planned architecture:** `docs/ARCHITECTURE.md` and `docs/DAAVA_MASTER_IMPLEMENTATION_PLAN.md`.
- **Actual architecture:** a config loader plus the reusable `starter_kit`.

This document records the gaps and proposes a target that fits the constraints:
- zero spend
- 7 days
- local SIE
- the official Track 1 requirements

## 1. Gaps between plan and reality

| Layer | Planned | Actual | Gap / risk |
|---|---|---|---|
| Planner LLM | OpenAI SDK against SIE `/v1` with Qwen3.5-4B, or a frontier LLM | `kit.llm.LocalPlanner` (Ollama `qwen3.5:2b` / `gemma4:e2b`), tested live once (1 run, starter-kit demo) | 4B on SIE is skipped locally and Serverless is paid. **Use Ollama.** |
| Perception (SIE) | bge-m3, rerankers, GLiNER, Whisper, GLM-OCR, Qwen3Guard | Models cached; **no successful local inference yet** | Critical: REQ-01 depends on it (DAAVA-030) |
| Guard | Qwen3Guard-Gen-4B | none | Paid only; needs DECISION-02 |
| OCR | GLM-OCR / PaddleOCR-VL | none | Paid / untested. Not needed for ≥3 formats. |
| Financial engine | Rules R-101…R-104 in prose | none | Needs exact spec (DAAVA-008) |
| Storage | PostgreSQL (ARCH) / SQLite (plan) | none | SQLite, stdlib |
| API | FastAPI | none (the kit has a FastAPI demo server) | Straightforward |
| Messaging | Kapso live + emulator | Kapso mocks in kit (verified 11/11 earlier) | Keep mock-first; live keys exist and are dangerous by default |
| UI | Next.js workspace | empty | Single-file UI recommended (DECISION-04) |
| Evaluation | Plan with invented baselines | `kit.evals` harness, no data | Data first (DAAVA-016…021) |

## 2. Design principles for the target

1. **A deterministic spine, with models at the edges.** Models only perceive: read, transcribe, find candidates, check outbound text. Money, dates, eligibility and status changes are pure Python with Decimal. This follows CLAUDE.md "Implementation principles", and the kit does the same.
2. **Every number carries its evidence.** Each extracted or decided value holds an `EvidenceRef` (document sha256, page, span, quote). The dossier is just these refs assembled.
3. **Abstain by contract.** Matchers return candidates with scores. A separate policy decides Match or Abstain, and the thresholds come from the dev split.
4. **Fail closed on the way out.** No outbound message goes out without guard `Safe`, and no money is committed without a human approval record.
5. **Zero spend by construction.**
   - Local URLs are the defaults.
   - The config refuses a Serverless URL at budget 0.
   - The sender is dry-run by default.
   - The paid planner is never wired up.
6. **Reuse the kit.** Do not fork `kit/*`; wrap it.

## 3. Target component diagram

```mermaid
flowchart TB
  subgraph Inputs
    WA[WhatsApp text / voice<br/>Kapso webhook (mock-first)]
    PDF[Scheme circular PDF]
    CSV[ERP ledger / invoice CSV]
    IMG[Photo - optional]
  end
  WA --> R[ingestion/router]
  PDF --> R
  CSV --> R
  IMG -.-> R
  R --> N[normalize: script, amounts, dates<br/>kit.india]
  R --> V[voice: SIE whisper<br/>or Kapso transcript]
  R --> P[pdf: pypdf text + page spans]
  V --> N
  N --> X[extraction: regex + SIE extract]
  P --> X
  X --> XV{extraction verifier}
  XV -- unverified --> CL[clarify]
  XV --> M[matching: BM25 + SIE bge-m3 + SIE reranker]
  M --> AB{abstention policy}
  AB -- abstain --> CL
  AB --> E[engine: rules R-101..R-106<br/>Decimal, deterministic]
  CSV --> E
  E --> EX[explain: templated rationale]
  EX --> D[dossier JSON + evidence]
  D --> RP[reply in sender language]
  CL --> RP
  RP --> G{guard: model + deterministic<br/>fail-closed}
  G -- blocked --> H[human review]
  G --> Q[approval queue<br/>kit.ApprovalGate]
  Q -- approved by human --> S[sender: mock outbox<br/>live only with explicit flag]
  subgraph Agent
    PL[LocalPlanner Ollama / ScriptedPlanner] --> T[typed tools] --> VER[verifiers + 1 repair turn]
  end
  T -.drives.-> X & M & E & D & RP
  ST[(SQLite: messages, claims,<br/>approvals, hash-chained audit)]
  D --> ST
  Q --> ST
  API[FastAPI 127.0.0.1] --> UI[single-file UI: inbox, dossier, approvals, trace]
  ST --> API
```

## 4. Where SIE is used (REQ-01) and the fallback

| Job | SIE model (local) | Cached? | Deterministic baseline it must beat | If it fails or loses |
|---|---|---|---|---|
| Candidate retrieval | `BAAI/bge-m3` encode | yes | BM25 over aliases | BM25 only |
| Reranking / confidence | `Qwen/Qwen3-Reranker-0.6B` score | yes | RRF score | RRF score with calibrated thresholds |
| Entity extraction | `fastino/gliner2-large-v1` or `urchade/gliner_multi-v2.1` extract | **no** (approval needed) | regex + `kit.india` normalisers | regex + local LLM, verified |
| Speech | `openai/whisper-large-v3-turbo` | yes (load timed out once) | Kapso-provided transcript | ask sender to type |
| PII in logs | `urchade/gliner_multi_pii-v1` | yes (load timed out once) | regex + checksum (F1 0.959 on 48 fictional lines) | regex only |
| Guard | per DECISION-02 | — | deterministic outbound checks | **block all sends** (fail-closed) |

REQ-01 needs at least one SIE model doing real work in the demo. The ablation (DAAVA-073) decides which ones stay. If none beats its baseline, the honest outcome is that SIE is kept for ASR and extraction, where no strong deterministic baseline exists.

## 5. Data model (summary)

Each model lives in `apps/daava/backend/models/`:
- `Money`, `Quantity`
- `Scheme`, `Slab`
- `Sku`, `Party`, `InvoiceLine`, `LedgerEntry`
- `EvidenceRef`, `ClaimLine`, `Claim`, `ClaimStatus`
- `InboundMessage`, `OutboundMessage`

Status transitions:

```
DRAFT → NEEDS_CLARIFICATION ⇄ DRAFT
DRAFT → ON_HOLD (rule hold) → DRAFT (after human fix)
DRAFT → PENDING_APPROVAL → APPROVED (human only) → SUBMITTED
                         → REJECTED (human, reason required)
```

## 6. Agent vs workflow

The brief asks for an *agent*. The money path, though, must be deterministic. The design:
- a **deterministic pipeline** (`engine/pipeline.py`) for the money path, and
- a **planner** for intent, clarification dialogue and investigating unclear inputs.

The planner acts only through typed tools, and verifiers check its result. This is the defensible split for judges: the agent decides *what to look at and ask*, while code decides *how much money*.

## 7. Open architecture decisions (user)

| ID | Decision | Recommendation [ours] |
|---|---|---|
| DECISION-01 | Zero spend vs using the free $20 Serverless credits | Keep zero spend; revisit only if DAAVA-030 fails by end of Day 1 |
| DECISION-02 | Guard model | Test a local Ollama guard model first; if none, ask about Serverless Qwen3Guard on promo credits |
| DECISION-04 | UI stack | Single-file HTML served by FastAPI |
