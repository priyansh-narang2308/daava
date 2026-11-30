# 01: Project Decision & Track Evaluation Report

> **Audit 2026-11-30:** statuses, numbers and file paths below are planning targets, not results. Items marked `[unmeasured]`, `[unsourced]` or `[audit: …]` were checked against the code and official text and are not supported yet. Current status: [docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md](implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md) · progress: [docs/implementation/IMPLEMENTATION_PROGRESS.md](implementation/IMPLEMENTATION_PROGRESS.md).

**Event:** Infer-a-Thon 2026 (Superlinked × Geek Room)  
**Date:** November 30, 2026  
**Status:** Approved for Implementation Planning  
**Decision Gate:** Track 1 Selected — Product: **Daava (Trade Promotion & Scheme Claim Recovery Agent)**  

---

## 1. Executive Summary & Track Comparison

The official problem statements released for Infer-a-Thon 2026 present two distinct tracks:
1. **Track 1 (Agentic Businesses in India):** Multimodal, multilingual transaction agents that turn messy WhatsApp, voice, photos, and paper into verifiable business transactions.
2. **Track 2 (Agentic Engineering):** Software engineering agents that work on substantial repositories (50k+ LOC) or running systems (e.g. Kubernetes), using tools, self-verification, and safety controls.

### Track Selection Matrix

| Evaluation Dimension | Track 1: Agentic Businesses in India | Track 2: Agentic Engineering |
|---|---|---|
| **Alignment with Indian Context** | **10/10** (Deeply rooted in MSME trade realities) | **5/10** (Global engineering workflow; not India-specific) |
| **Multimodal Depth (3+ formats)** | **10/10** (Text, Voice, Photo, PDF, CSV) | **6/10** (Primarily text/code; optional logs/screenshots) |
| **Multilingual Requirement** | **10/10** (English, Hindi, Hinglish) | **3/10** (Code is English-only; comments rarely bilingual) |
| **Meaningful SIE Primitives** | **10/10** (OCR, ASR, NER, Dense/Sparse Embeddings, Reranking, Guardrails) | **8/10** (Retrieval, Reranking, AST/Log NER, Guardrails) |
| **Demonstrable Proof of Correctness** | **10/10** (Deterministic ledger reconciliation, slab rules, invoice math) | **9/10** (Green tests, passing health probes, diffs) |
| **Risk of Demo Failure** | **Low-Medium** (Deterministic business logic, mock/live WhatsApp) | **High** (Local K8s/compiler flakiness in live environments) |
| **Uniqueness & Differentiation** | **9.5/10** (Unaddressed B2B niche: ₹ billions lost in trade promotions) | **7/10** (High saturation: DevOps/SRE copilots, PR bots) |
| **Final Recommendation** | **SELECTED (Score: 9.3/10)** | **REJECTED (Score: 7.2/10)** |

---

## 2. In-Depth Evaluation of Candidates

### Track 1 Candidates (Agentic Businesses in India)

#### Candidate 1.1: Daava — Trade Promotion & Scheme-Claim Recovery Agent (WINNER)
- **Problem:** FMCG, pharma, paints, and consumer durables brands run complex monthly promotional schemes ("Buy 50 cases of Brand X, get ₹15/case cash discount; achieve 10% MoM volume growth for a ₹5,000 kicker; photograph end-cap display for ₹1,200 POS credit"). Distributors execute these schemes across hundreds of retail stores. Scheme circulars arrive as WhatsApp PDF scans or blurry photos. Proof of performance is scattered across ERP invoices, transporter lorry receipts (LRs), WhatsApp photos of store shelves, and voice notes from field sales reps ("Sharmaji ko 2 extra case diya display ka, note kar lo").
- **Current Broken Reality:** At month end, distributor accountants spend 2–3 weeks manually cross-referencing messy circulars, tallying invoices, and filling brand claim Excel templates. Brands routinely reject 15–30% of claims due to calculation errors, missing delivery photos, or missed submission windows. Indian distributors lose 1.5% to 3% of their net operating margin directly to uncollected or rejected trade promotion claims.
- **Workflow:**
  - *Input Formats (4):* PDF/Photo scheme circulars, WhatsApp voice notes from sales reps, scanned delivery receipts/invoices, and ERP sales ledgers (CSV).
  - *Languages (2):* English, Hindi/Hinglish.
  - *SIE Primitives Utilized:*
    - `extract`: Multimodal OCR (`PaddleOCR-VL-1.5` / `docling` / `zai-org/GLM-OCR`) for extracting terms from scanned circulars; zero-shot NER (`urchade/gliner_multi-v2.1`) for extracting scheme slabs, SKU names, dealer names, and invoice line items.
    - `encode` & `score`: Hybrid embeddings (`BAAI/bge-m3`) and reranker (`BAAI/bge-reranker-v2-m3`) to match colloquial retailer and product names to ERP master catalogs and scheme clauses.
    - `guard`: `Qwen/Qwen3Guard` verifying outbound WhatsApp messages to reps and distributors.
    - `generate`: Formulating structured explanations in Hindi and English.
  - *Rules Engine:* Deterministic eligibility validation (date window, volume threshold slabs, duplicate claim detection, GST calculation).
  - *Approval Gate:* Every claim submission package and debit note requires human approval before dispatch.
  - *Abstention:* If SKU match confidence < 0.75 or invoice date is ambiguous, the agent abstains and asks the user for clarification in their language.
- **Why It Wins:** Perfectly fulfills every mandatory requirement of Track 1, addresses a massive unserved economic leak in Indian supply chains, has zero direct hackathon competitor overlap, and avoids the generic "WhatsApp Order Desk" trap.

#### Candidate 1.2: Milaan — Evidence-Backed B2B Ledger Reconciliation
- **Concept:** Reconciling two diverging party ledgers (supplier vs buyer) across invoices, bank/UPI statements, and WhatsApp debit/credit chits.
- **Evaluation:** High technical feasibility, but fundamentally an accounting reconciliation tool. Existing Indian SaaS platforms (Tally Prime, Clear, CaptainBiz) already offer ledger matching. While useful, it lacks the multi-party agentic dynamism and high-stakes trade negotiation of scheme recovery.
- **Status:** Rejected in favor of Daava.

#### Candidate 1.3: WhatsApp Order Desk (The Official Example)
- **Concept:** FMCG distributor order desk matching voice notes, chits, and texts to catalog SKUs and checking inventory/credit.
- **Evaluation:** Explicitly discouraged by the organizers: *"Or build one of the examples. That's fine too, but expect to be compared directly with other teams that picked the same one."* [unsourced: this sentence is not in docs/competition/OFFICIAL_PROBLEM_STATEMENTS.md] Furthermore, established Indian startups already dominate this space (OrderDak, Tagaada).
- **Status:** Eliminated to avoid commodity comparison.

---

### Track 2 Candidates (Agentic Engineering)

#### Candidate 2.1: Autonomous SRE Incident Remediation Agent ("KubeSentry")
- **Concept:** Running on a local Kubernetes cluster (Kind/Minikube), diagnosing CrashLoopBackOff, OOMKilled, and failing probes, using SIE for log error extraction and runbook reranking, proposing and verifying patches.
- **Evaluation:** Strong technical depth, but high live-demo risk. Local Kubernetes clusters frequently encounter Docker-in-Docker resource constraints, network timeout issues during live judging, and prolonged image pull delays. Additionally, numerous open-source tools (K8sGPT, Rootly) already address this pattern.
- **Status:** Rejected due to live demonstration risk.

#### Candidate 2.2: PII Leak Plumber
- **Concept:** Scanning a 50k+ LOC repository for leaked secrets and Indian personal identifiers (Aadhaar, PAN, GSTIN, UPI, API keys) using AST analysis + regex + SIE NER, then auto-generating patches, adding redaction middleware, and verifying with pytest.
- **Evaluation:** High verifiability and safe local execution, but fundamentally functions as a security linting tool rather than a fully autonomous agent that executes a complete end-to-end human workflow.
- **Status:** Rejected.

#### Candidate 2.3: Code Migration Agent (The Official Example)
- **Concept:** Porting legacy Python 2 to Python 3 or Java to Rust module-by-module.
- **Evaluation:** Suffers from the official example penalty. Compiler edge cases and test synthesis unpredictability create severe 7-day delivery risks.
- **Status:** Eliminated.

---

## 3. Mandatory Track 1 Requirements Compliance Matrix for Daava

| Official Mandatory Requirement | How Daava Satisfies It | Implementation Component |
|---|---|---|
| **1. Use Superlinked SIE** | Core specialized inference: OCR, NER, Hybrid Matching, Reranking, Guardrails | `starter_kit/sie.py` / SIE Serverless |
| **2. At least 3 input formats** | 4 formats: (1) WhatsApp Text/Hinglish, (2) Audio Voice Notes, (3) Photo/Scanned Receipts, (4) PDF Circulars/Invoices | Media ingestion pipeline & Docling / Whisper |
| **3. At least 2 languages** | English and Hindi (including mixed Romanized Hinglish) | Native multilingual models (`bge-m3`, `gliner_multi-v2.1`, Qwen3) |
| **4. Extract structured typed fields** | Typed Pydantic schemas: Scheme slabs, SKU codes, volume tiers, payout rates, invoice dates, GSTINs, claim amounts | `starter_kit/india.py` & GLiNER NER |
| **5. Match messy names & references** | Fuzzy SKU/Retailer resolution ("Britannia 100g green wala" $\to$ SKU-BRIT-504) against ERP master list | Hybrid search (`bge-m3` dense + sparse) + `bge-reranker-v2-m3` |
| **6. Show match confidence** | Quantified confidence score (0.00 to 1.00) displayed on every matched entity | Normalized similarity & reranker cross-entropy score |
| **7. Abstain when uncertain** | If top candidate confidence < 0.75 or margin between top-2 is < 0.10 [untested; ARCHITECTURE.md says 0.15; to be calibrated in DAAVA-051], agent abstains and requests clarification | Explicit abstention threshold logic |
| **8. Make decisions using rules & history** | Deterministic business rules: Scheme date window, volume tier thresholds, duplicate claim prevention, historical claim status | Deterministic Rules Engine |
| **9. Explain the decision** | Human-readable audit explanation citing exact scheme clause, invoice number, and math formula | Transparent reasoning generator |
| **10. Reply in other person's language** | Outbound messages formulated in the user's incoming language (Hindi or English) | Multilingual responder module |
| **11. Check outbound messages with Guard** | Every outbound message is validated through SIE guard model before dispatch | `Qwen/Qwen3Guard` integration |
| **12. Human approval for money commitment** | Hard approval gate before generating debit notes or submitting claims to brand portals | Interactive human-in-the-loop review queue |
| **13. Produce structured JSON output** | Generates verified Claim Submission JSON alongside WhatsApp confirmation messages | Schema-validated JSON export |

---

## 4. Mandatory Demo Cases Specification

Daava will showcase the 5 mandatory scenarios required by the competition:

1. **Case 1: Normal End-to-End Claim (Happy Path)**
   - *Input:* WhatsApp message in Hinglish with PDF invoice attached for 60 cases of Detergent.
   - *Result:* Matched to "Monsoon Mega Slabs" scheme; tier threshold met (50+ cases = ₹20/case discount); claim of ₹1,200 generated; explained clearly in Hinglish.
2. **Case 2: Messy Multilingual Voice Note Resolution**
   - *Input:* 15-second Hindi voice note from a field rep: *"Bhaiya, Gupta General Store ne 30 peti Bourbon aur 20 peti Marie Gold liya hai scheme circular ke hisab se claim dalo."*
   - *Result:* Transcribed via Whisper, messy names matched via SIE embeddings and reranker to exact catalog SKU codes with confidence 0.88 [scenario target, unmeasured]; matching verified against sales ledger.
3. **Case 3: Ambiguous Case with Intelligent Abstention**
   - *Input:* WhatsApp text: *"Bhaiya 25 case biscuit ka scheme claim banana"* (does not specify Marie, Bourbon, or Glucose).
   - *Result:* Agent detects multiple matching SKUs with low confidence gap; abstains from guessing; replies in Hindi: *"Gupta Traders, aapne kaunse biscuit ka claim bola hai? Marie Gold (₹15/case) ya Bourbon (₹25/case)?"*
4. **Case 4: Rule-Based Hold / Rejection**
   - *Input:* Photo of delivery invoice dated November 25, 2026 for a scheme that expired on November 15, 2026.
   - *Result:* Scheme terms extracted; agent detects invoice date outside eligible scheme window; claim held/flagged with explicit citation: *"Rule R-102 Violated: Invoice date 25-Nov-2026 is after scheme end date 15-Nov-2026."*
5. **Case 5: Money Commitment Requiring Human Approval**
   - *Input:* Valid high-value quarterly incentive claim for ₹45,000 across 500 cases with transporter lorry receipts attached.
   - *Result:* Full dossier assembled with invoice cross-references and mathematical proof; state set to `PENDING_HUMAN_APPROVAL`; debit note execution blocked until distributor principal signs off.

---

## 5. Closest Existing Global Product & Differentiation

- **Closest Existing Global Product:** Enable (UK/US B2B Rebate Management) and Flintfox (Trade Revenue Management). [unsourced: no URL yet; DAAVA-077]
- **Why They Fail in India:**
  - They require clean, standardized EDI feeds or ERP API integrations (SAP/Oracle).
  - They completely fail when inputs arrive as WhatsApp photos of handwritten chits, Hindi voice notes from drivers, or blurry scanned distributor circulars.
  - They have zero understanding of Indian trade practices (cash discounts, display payouts, hazaar/lakh numbering, GST credit notes).
- **Daava's Differentiation:** Purpose-built for the Indian distribution reality. It ingests the messy physical and digital artifacts of Indian trade, runs multimodal extraction and catalog resolution, and generates structured, audit-ready claims with mathematical certainty.
