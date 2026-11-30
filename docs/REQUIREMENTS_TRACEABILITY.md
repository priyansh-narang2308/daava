# Requirements Traceability Matrix: Daava

> **Audit 2026-11-30:** statuses, numbers and file paths below are planning targets, not results. Items marked `[unmeasured]`, `[unsourced]` or `[audit: …]` were checked against the code and official text and are not supported yet. Current status: [docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md](implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md) · progress: [docs/implementation/IMPLEMENTATION_PROGRESS.md](implementation/IMPLEMENTATION_PROGRESS.md).

**Track:** Track 1 (Agentic Businesses in India)  
**Status:** Inactive Build Phase (Analysis Complete, Ready for Execution) [audit: every requirement below is Not started; the target files and tests listed do not exist yet]  

---

## 1. Mandatory Requirements Traceability

| ID | Official Mandatory Requirement | Technical Implementation | Target File / Module | Verification / Test Case | Status |
|---|---|---|---|---|---|
| **REQ-01** | Use Superlinked SIE | Hybrid encode (`bge-m3`), cross-encoder reranking (`bge-reranker-v2-m3`), entity extraction (`gliner`), guard (`Qwen3Guard`) | `starter_kit/sie.py`, `apps/daava/backend/sie_inference/` | Unit tests in `starter_kit/tests/test_sie.py` | Ready |
| **REQ-02** | At least 3 input formats | 4 formats: (1) WhatsApp Text/Hinglish, (2) Audio voice notes, (3) Scanned receipts/photos, (4) PDF circulars/invoices | `apps/daava/backend/ingestion/` | `test_multimodal_ingestion.py` covering all 4 types | Ready |
| **REQ-03** | At least 2 languages | English and Hindi / Hinglish supported natively | `apps/daava/backend/ingestion/normalizer.py` | Bilingual test fixtures in `data/transcripts/` | Ready |
| **REQ-04** | Extract structured typed fields | Pydantic models for Scheme, InvoiceLineItem, Dealer, ClaimRecord | `starter_kit/india.py`, `apps/daava/backend/models/` | Pydantic schema validation tests | Ready |
| **REQ-05** | Match messy names & references | Hybrid dense/sparse search + cross-encoder reranker against ERP master catalog | `starter_kit/retrieval.py` | `test_messy_catalog_matching.py` | Ready |
| **REQ-06** | Show match confidence | Quantified confidence score (0.00 to 1.00) attached to every resolution | `starter_kit/retrieval.py` | Reranker score normalization assertions | Ready |
| **REQ-07** | Abstain when uncertain | Confidence threshold gate (< 0.75 or margin < 0.10 triggers question) | `apps/daava/backend/rules/abstention.py` | `test_abstention_on_ambiguous_sku.py` | Ready |
| **REQ-08** | Make call using rules & history | Deterministic rules engine: Scheme validity window, volume slabs, duplicate checks | `apps/daava/backend/rules/engine.py` | Deterministic unit tests with ground truth | Ready |
| **REQ-09** | Explain why (decision rationale) | Generates audit explanation citing exact scheme clause and invoice line items | `apps/daava/backend/rules/explainer.py` | Rationale string check in claim payload | Ready |
| **REQ-10** | Reply in other person's language | Bilingual response generation in Hindi / Hinglish or English | `apps/daava/backend/messaging/responder.py` | Language matching test against input locale | Ready |
| **REQ-11** | Guard model on outbound messages | Outbound text screened through `Qwen/Qwen3Guard` before transmission | `apps/daava/backend/sie_inference/guard.py` | `test_outbound_guardrail.py` | Ready |
| **REQ-12** | Human approval before money committed | Debit notes and claim payouts held in `PENDING_APPROVAL` until confirmed | `starter_kit/approvals.py` | State machine transition test | Ready |
| **REQ-13** | Produce structured JSON + messages | Exports verified Claim Dossier JSON along with outbound WhatsApp payload | `apps/daava/backend/api/` | JSON schema validation test | Ready |

---

## 2. Mandatory Demonstration Scenarios Traceability

| Demo Case | Scenario Name | Input Artifact | Expected Agent Action | Verification Proof |
|---|---|---|---|---|
| **DEMO-01** | Happy Path End-to-End Claim | WhatsApp text + PDF invoice (Hinglish) | Matches "Monsoon Slabs", validates 60 cases (>50 tier), calculates ₹1,200 claim | Validated Claim JSON + Hindi confirmation message |
| **DEMO-02** | Messy Voice Note Resolution | 15s Hindi voice note from field rep | Transcribes, matches "Gupta Store" & colloquial SKU names to ERP with 0.88 score | Transcript + matched catalog IDs + audit log |
| **DEMO-03** | Ambiguous Case (Abstention) | Incomplete WhatsApp request ("biscuit claim") | Detects multiple SKUs without clear winner; abstains and asks clarification | System status = `NEEDS_CLARIFICATION`, query sent |
| **DEMO-04** | Rule-Based Hold / Rejection | Invoice dated after scheme expired | Flags date window violation (Rule R-101); holds claim | Rejection code `R-101_DATE_EXPIRED` in audit trail |
| **DEMO-05** | Human Approval Gate | High-value claim (₹45,000) with LRs | Assembles full dossier, blocks money action until accountant signs off | Status = `PENDING_HUMAN_APPROVAL`, money locked |
