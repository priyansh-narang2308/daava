# Daava: Master Implementation Plan (80 Tasks)

**Product:** Daava (Distributor-Side Proactive Trade-Entitlement Recovery Agent)
**Track:** Track 1: Agentic Businesses in India
**Competition:** Infer-a-Thon 2026 (Superlinked × Geek Room)
**Submission Deadline:** December 7, 2026
**Execution Mode:** Task-by-task sequential build with verification and user review gates.

---

## Milestone 0: Security, Repository & Infrastructure Setup (Tasks 1–8)

- [x] **Task 1: Repository Initialization & Secret Isolation**
  - Initialized Git repository cleanly (`052ee35`).
  - Added root `.gitignore` excluding `superlinked.txt`, `.env`, `*.env`, `.sie-local/`, and virtual environments.
  - Sanitized all hardcoded keys and credentials across code and documentation.
  - Confirmed `superlinked.txt` is uncommitted and excluded from git tracking.

- [x] **Task 2: Environment Configuration & Settings Loader**
  - Created `apps/daava/backend/.env.example` defining configuration variables (`SIE_BASE_URL`, `SIE_API_KEY`, `SIE_BUDGET_USD`, `KAPSO_API_KEY`, `KAPSO_PHONE_NUMBER_ID`, `KAPSO_WEBHOOK_SECRET`).
  - Created `apps/daava/backend/config.py` with secret masking (`repr=False`), budget safeguards ($\le \$20.0$), and zero-spend defaults.
  - Verified with 5 unit tests in `apps/daava/backend/tests/test_config.py` (all passed).

- [x] **Task 3: Directory Structure Scaffolding**
  - Created directory layout: `apps/daava/backend/engine/`, `rules/`, `sie/`, `ingestion/`, `api/`, `models/`, `apps/daava/data/` (catalogs, circulars, ledgers, evidence, audio), and `apps/daava/frontend/src/`.
  - Added package `__init__.py` files with architecture documentation; verified clean imports across all 6 subpackages.
  - Added synthetic data governance README in `apps/daava/data/README.md`.

- [ ] **Task 4: Python Backend Environment with `uv`**
  - Create `apps/daava/backend/pyproject.toml` specifying Python 3.12+, FastAPI, Uvicorn, Pydantic v2, `sie-sdk==0.11.1`, OpenAI SDK (for SIE tool calling), SQLite/SQLAlchemy, and Pytest.
  - Lock dependencies with `uv lock` and verify installation in `.venv`.

- [ ] **Task 5: Next.js + Tailwind CSS Frontend Scaffolding**
  - Scaffold modern React / Next.js enterprise UI inside `apps/daava/frontend/`.
  - Configure Tailwind CSS, Lucide icons, and component structure.

- [ ] **Task 6: SIE Client & Budget Guard Harness**
  - Implement `apps/daava/backend/sie/client.py` wrapping `sie_sdk.SIEClient`.
  - Add request-level token estimation, response `credits_debited` tracking, and strict $20 budget ceiling enforcement.

- [ ] **Task 7: Database & Persistence Layer Setup**
  - Implement SQLite database initialization in `apps/daava/backend/db.py` with WAL mode for local reliability.
  - Define migration-free table initialization for transactions, schemes, claims, and audit logs.

- [ ] **Task 8: FastAPI Base Server & Health Endpoints**
  - Implement `apps/daava/backend/api/server.py` with CORS, structured logging, request ID tracking, and `/health` route.
  - Verify server starts and responds to HTTP queries.

---

## Milestone 1: Domain Entities & Deterministic Financial Engine (Tasks 9–18)

- [ ] **Task 9: Master FMCG Entities Data Model**
  - Define Pydantic models for `Principal` (Manufacturer), `Distributor`, `ProductCategory`, `SKU`, and `ProductAlias`.
  - Add validation for GSTIN, PAN, and Indian business identifiers.

- [ ] **Task 10: Scheme & Slab Entities Data Model**
  - Define models for `Scheme`, `SchemeVersion`, `VolumeSlab`, `DisplayCondition`, `PayoutCap`, and `SchemeExclusion`.
  - Support scheme types: Primary Volume Slab, Display Incentive, Secondary Pass-Through.

- [ ] **Task 11: Transaction & Evidence Data Model**
  - Define models for `PurchaseInvoice`, `InvoiceLineItem`, `DeliveryChallan`, `CreditNote`, and `PriorClaim`.
  - Ensure every line item links to SKU, quantity, rate, tax, and source file reference.

- [ ] **Task 12: Entitlement Investigation & Claim Dossier Data Model**
  - Define models for `InvestigationState`, `DiscoveredEntitlement`, `ClaimDossier`, `ApprovalGate`, and `AuditEvent`.
  - Ensure full traceability from source document page to final rupee figure.

- [ ] **Task 13: Deterministic Rule R-101 (Scheme Date Window Validator)**
  - Implement pure Python validator checking invoice date against scheme start date, end date, and grace periods.
  - Return exact rule violation citations on mismatch.

- [ ] **Task 14: Deterministic Rule R-102 (Volume Slab Engine)**
  - Implement tiered quantity slab calculator supporting both incremental tiers and retroactive (cliff) slabs.
  - Compute qualifying cases, applied tier rate, and remaining cases to next tier.

- [ ] **Task 15: Deterministic Rule R-103 (Duplicate & Over-Claim Detector)**
  - Implement invoice number and line hash tracking against settled claims and prior credit notes.
  - Prevent double-claiming of the same invoice or volume tranche.

- [ ] **Task 16: Deterministic Rule R-104 (INR Financial Math & Tax Engine)**
  - Implement decimal-safe financial math for claim payouts.
  - Explicitly isolate GST calculation (tax treatment verified per scheme rule rather than assumed).

- [ ] **Task 17: Human-in-the-Loop Scheme Rule Verification Gate**
  - Implement approval mechanism that requires human confirmation before extracted scheme rules become active.
  - Track scheme approval timestamp, approving principal, and rule version.

- [ ] **Task 18: Financial Engine Unit Test Suite**
  - Write comprehensive tests in `backend/tests/test_rules.py` covering Rules R-101 to R-104.
  - Assert 100% deterministic math without model-generated calculations.

---

## Milestone 2: Multimodal Ingestion Pipeline (Tasks 19–28)

- [ ] **Task 19: ERP Sales & Purchase CSV Ingestion Parser**
  - Implement `backend/ingestion/csv_parser.py` supporting Tally, Busy, and generic CSV sales ledgers.
  - Normalize dates, SKU names, billed quantities, invoice numbers, and taxes.

- [ ] **Task 20: PDF Scheme Circular Parser with `docling`**
  - Implement `backend/ingestion/pdf_parser.py` converting multi-page brand circulars to structured Markdown.
  - Preserve tables, slabs, validity dates, and bulleted exclusions.

- [ ] **Task 21: Scanned Document & Receipt OCR with `zai-org/GLM-OCR`**
  - Implement `backend/ingestion/ocr_parser.py` calling SIE GLM-OCR for camera photos of delivery challans and chits.
  - Extract text and bounding boxes with confidence scores.

- [ ] **Task 22: Audio Voice Note Transcriber with `openai/whisper-large-v3-turbo`**
  - Implement `backend/ingestion/audio_parser.py` transcribing `.ogg`, `.mp3`, and `.m4a` WhatsApp voice notes.
  - Support Hindi, Hinglish, and English audio.

- [ ] **Task 23: Consented Phone Call Audio / Transcript Ingestion**
  - Implement handler for recorded calls and transcripts with mandatory consent flag logging.
  - Extract conversational commitments made by brand sales officers.

- [ ] **Task 24: Zero-Shot Entity Extraction with `urchade/gliner_multi-v2.1`**
  - Implement `backend/sie/gliner_extractor.py` extracting `brand_name`, `target_sku`, `slab_quantity`, `payout_rate`, `validity_date`.
  - Validate extracted entities against domain schemas.

- [ ] **Task 25: REST Endpoint: Document Upload (`POST /api/ingest/document`)**
  - Build endpoint accepting PDF/image circulars and saving original files with SHA-256 hashes.
  - Trigger asynchronous OCR and layout extraction.

- [ ] **Task 26: REST Endpoint: Ledger Upload (`POST /api/ingest/ledger`)**
  - Build endpoint accepting distributor CSV ledgers.
  - Validate rows and ingest transactions into SQLite database.

- [ ] **Task 27: REST Endpoint: Audio Upload (`POST /api/ingest/audio`)**
  - Build endpoint accepting voice notes and returning transcription with timestamps.

- [ ] **Task 28: Ingestion Pipeline Integration Test Suite**
  - Test ingestion of 1 PDF circular, 1 CSV ledger, 1 Challan image, and 1 Hindi audio note.

---

## Milestone 3: Semantic Catalogue Matching & Abstention Engine (Tasks 29–38)

- [ ] **Task 29: Master FMCG SKU Registry Implementation**
  - Create synthetic FMCG master catalog in `data/master_catalog.json` with 50+ real-world products (Britannia, Parle, ITC, Dabur, Nestlé).
  - Include official SKU codes, MRP, pack sizes, and standard trade units.

- [ ] **Task 30: Hybrid Dense + Sparse Index with `BAAI/bge-m3`**
  - Implement `backend/sie/hybrid_search.py` generating dense 1024-dim vectors and learned sparse vectors.
  - Build fused search index using Reciprocal Rank Fusion (RRF).

- [ ] **Task 31: Colloquial Trade Alias Lexicon**
  - Implement Hindi/Hinglish trade vocabulary normalizer ("peti" = case, "khoka" = carton, "chota pack", "butter biscuit").
  - Map informal trade descriptions to search queries.

- [ ] **Task 32: Cross-Encoder Reranker with `Qwen/Qwen3-Reranker-4B`**
  - Implement `backend/sie/reranker.py` scoring candidate SKUs against colloquial query text.
  - Extract cross-attention relevance logits.

- [ ] **Task 33: Confidence Score & Margin Calibrator**
  - Implement score calibration converting cross-encoder logits into calibrated match confidence.
  - Compute margin between top-1 candidate and top-2 candidate.

- [ ] **Task 34: Strict Abstention Policy Engine**
  - Implement decision logic: Accept match if Score $\ge 0.75$ AND Margin $\ge 0.15$.
  - Abstain and trigger clarification if criteria not met.

- [ ] **Task 35: Clarification Prompt Generator**
  - Formulate unambiguous clarification questions when multiple SKUs match (e.g. Marie 120g vs Marie 250g).
  - Generate response in the speaker's language (Hindi or English).

- [ ] **Task 36: REST Endpoint: SKU Resolution (`POST /api/matching/resolve`)**
  - Expose endpoint accepting colloquial text and returning matched SKU, confidence, and abstention status.

- [ ] **Task 37: Retrieval Baseline & Ablation Suite**
  - Build comparative benchmark: BM25 lexical baseline vs SIE BGE-M3 + Qwen3 Reranker.
  - Measure accuracy on colloquial Hindi trade terms.

- [ ] **Task 38: Catalogue Matching Unit & Integration Tests**
  - Write tests in `backend/tests/test_matching.py` verifying exact match, colloquial alias resolution, and abstention.

---

## Milestone 4: Autonomous Tool-Using Investigation Agent (Tasks 39–48)

- [ ] **Task 39: Agent Tool Registry & Strict Schemas**
  - Define OpenAI-compatible tool specifications in `backend/engine/tools.py` with typed Pydantic arguments.

- [ ] **Task 40: Tool Implementation: Scheme Inspection**
  - Implement `inspect_scheme_circular(file_id)` and `extract_scheme_rules(file_id)`.

- [ ] **Task 41: Tool Implementation: Ledger & Catalog Query**
  - Implement `query_sales_ledger(sku_id, start_date, end_date)` and `search_catalogue(query)`.

- [ ] **Task 42: Tool Implementation: Product & Invoice Resolution**
  - Implement `resolve_product_reference(text)` and `retrieve_invoice_evidence(invoice_no)`.

- [ ] **Task 43: Tool Implementation: Claims History & Deduplication**
  - Implement `retrieve_claim_history(distributor_id)` and `detect_duplicate_claim(invoice_no, scheme_id)`.

- [ ] **Task 44: Tool Implementation: Eligibility & Math**
  - Implement `evaluate_scheme_eligibility(scheme_id, transactions)` and `calculate_entitlement(units, rate, gst)`.

- [ ] **Task 45: Tool Implementation: Evidence Gap Analysis**
  - Implement `find_missing_evidence(claim_id)` and `request_missing_evidence(rep_contact, missing_item)`.

- [ ] **Task 46: Tool Implementation: Dossier Assembly**
  - Implement `create_claim_dossier(claim_id)` compiling the complete verified claim package.

- [ ] **Task 47: Investigation State Machine & Event Logger**
  - Implement `backend/engine/state_machine.py` with states: `IDLE`, `INGESTING`, `INVESTIGATING`, `AWAITING_EVIDENCE`, `NEEDS_REVIEW`, `READY_FOR_APPROVAL`, `APPROVED`.
  - Cap maximum agent iterations at 10 to prevent infinite loops.

- [ ] **Task 48: Tool-Calling Agent Runner**
  - Implement agent loop using SIE's OpenAI-compatible completions endpoint (`Qwen/Qwen3.5-4B`) with deterministic local execution.

---

## Milestone 5: First Complete Vertical Slice & Discovery End-to-End (Tasks 49–54)

- [ ] **Task 49: Synthetic Dataset 1: Britannia Diwali Scheme Circular (PDF)**
  - Generate realistic FMCG scheme circular: Britannia Diwali Volume Slab (Nov 1–20, 2026, 50+ cases = ₹20/case payout).

- [ ] **Task 50: Synthetic Dataset 2: Distributor ERP November Purchase Ledger (CSV)**
  - Generate ledger showing 52 cases of Good Day 120g purchased across 4 invoices in November.

- [ ] **Task 51: Synthetic Dataset 3: Supporting Invoices & Challans**
  - Create matching invoice PDFs and delivery challan images with realistic GSTINs, dates, and amounts.

- [ ] **Task 52: End-to-End Entitlement Discovery Pipeline**
  - Connect ingestion $\to$ rule extraction $\to$ human verification $\to$ ledger query $\to$ slab evaluation $\to$ potential entitlement discovery.

- [ ] **Task 53: Audit-Ready Claim Dossier Generation**
  - Output structured JSON matching Track 1 criteria: citations to 4 invoices, rule citation, slab derivation, and ₹1,040 payout amount.

- [ ] **Task 54: Vertical Slice Integration Test**
  - Write test verifying the complete end-to-end flow from raw files to verified claim dossier.

---

## Milestone 6: Kapso WhatsApp Integration & Outbound Safety Guardrails (Tasks 55–64)

- [ ] **Task 55: Phone-Number Webhook Receiver (`POST /api/webhooks/kapso`)**
  - Implement endpoint specifically subscribing to `whatsapp.message.received`.
  - Validate against project webhook misuse.

- [ ] **Task 56: HMAC-SHA256 Raw-Body Signature Verifier**
  - Verify `X-Webhook-Signature` header using raw request bytes and constant-time comparison (`hmac.compare_digest`).

- [ ] **Task 57: Webhook Idempotency & Deduplication Engine**
  - Check `X-Idempotency-Key` and message ID against cache to eliminate duplicate deliveries.

- [ ] **Task 58: Webhook Buffering & Batch Payload Unpacker**
  - Handle `batch: true` payloads and unpack multiple messages safely.

- [ ] **Task 59: Asynchronous Media Downloader**
  - Download voice notes and photo attachments before 4-minute/5-minute expiration.
  - Store locally with SHA-256 content verification.

- [ ] **Task 60: Outbound WhatsApp Message Dispatcher**
  - Implement client calling `POST https://api.kapso.ai/meta/whatsapp/v24.0/{phone_number_id}/messages`.
  - Manage 24-hour service window rules and template message formats.

- [ ] **Task 61: Outbound Safety Guardrail via `Qwen/Qwen3Guard-Gen-4B`**
  - Screen every outbound message through Qwen3Guard. Fail-closed: block message if guard fails or flags unsafe.

- [ ] **Task 62: Embedded WhatsApp Web Simulator**
  - Build interactive in-browser WhatsApp chat simulator dispatching identical webhook payloads for fail-safe live judging.

- [ ] **Task 63: Delivery Status Event Handlers**
  - Handle `whatsapp.message.sent`, `delivered`, and `failed` events to update message audit status.

- [ ] **Task 64: Kapso Integration & Security Test Suite**
  - Write tests verifying signature verification, replay prevention, and guardrail blocking.

---

## Milestone 7: Enterprise Frontend Investigation Workspace (Tasks 65–72)

- [ ] **Task 65: Executive Dashboard & Potential Entitlements KPI Header**
  - Build header showing Recoverable Amount (₹), Active Schemes, Audited Invoices, and Unclaimed Entitlements count.

- [ ] **Task 66: Scheme Circular Library & Extracted Rule Approval View**
  - Build UI showing ingested scheme PDFs, extracted slabs, and human verification approval toggles.

- [ ] **Task 67: Investigation Workspace & Step-by-Step Evidence Timeline**
  - Build interactive timeline displaying agent investigation steps, tool calls, and evidence collection milestones.

- [ ] **Task 68: Source Document & OCR Viewer**
  - Build split-view showing original PDF circular or challan photo alongside parsed Markdown.

- [ ] **Task 69: SKU Matching & Confidence Inspector**
  - Build visual component showing colloquial trade term, matched ERP SKU, confidence score bar, and margin.

- [ ] **Task 70: Deterministic Financial Calculation & Tax Breakdown**
  - Build audit card showing invoiced units, slab rate, formula derivation, and tax line items.

- [ ] **Task 71: Human-in-the-Loop Approval Queue & Debit Note Generator**
  - Build one-click approval action updating claim state and generating debit note export.

- [ ] **Task 72: Interactive WhatsApp Simulator Drawer**
  - Embed simulator panel on the dashboard allowing real-time chat with the agent during demos.

---

## Milestone 8: 5 Mandatory Demo Cases, Evaluation & Submission Hardening (Tasks 73–80)

- [ ] **Task 73: Demo Case 1: Proactive Unclaimed Entitlement Discovery**
  - Verify complete Scenario 1 execution with automated assertions.

- [ ] **Task 74: Demo Case 2: Messy Hindi Voice Note Product Alias Resolution**
  - Verify complete Scenario 2 execution with audio transcription and SKU resolution.

- [ ] **Task 75: Demo Case 3: Ambiguous SKU Abstention & WhatsApp Clarification**
  - Verify complete Scenario 3 execution where agent halts and queries rep.

- [ ] **Task 76: Demo Case 4: Expired Scheme Transaction Hold**
  - Verify complete Scenario 4 execution citing date window violation without creating claim.

- [ ] **Task 77: Demo Case 5: Missing Proof Request $\to$ Ingestion $\to$ HITL Approval**
  - Verify complete Scenario 5 execution reconstructing display banner proof and obtaining approval.

- [ ] **Task 78: Evaluation Harness & Benchmark Suite**
  - Measure and report actual extraction F1, matching precision, arithmetic accuracy, SIE latency, and cost.

- [ ] **Task 79: Official 4-Line README Anchor & Final Documentation**
  - Format repository README with mandatory 4-line anchor (`Workflow:`, `Input:`, `Action:`, `Proof:`).

- [ ] **Task 80: End-to-End Live Demo Dry Run & Freeze**
  - Execute end-to-end dry run script verifying zero failures across all 5 demo cases.
