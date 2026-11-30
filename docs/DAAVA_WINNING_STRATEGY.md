# Daava: Category-Defining Strategy & Competitive Audit

**Product:** Daava (Distributor-Side Proactive Trade-Entitlement Recovery Agent)  
**Track:** Track 1 (Agentic Businesses in India)  
**Date:** November 30, 2026  
**Status:** Approved for Implementation  

---

## 1. Why Daava Is a Category-Winning Product

### 1.1 The High-Stakes Reality of Indian B2B Trade
In India, the FMCG, pharmaceuticals, paints, lubricants, and consumer durables industries operate through hundreds of thousands of multi-brand independent distributors.
- Brands (Hindustan Unilever, ITC, Nestlé, Britannia, Dabur, Asian Paints) do not sell directly to 15 million kirana stores. They sell to distributors.
- To drive sales, brands run 10 to 30 overlapping promotional "schemes" every month:
  - **Volume Slabs:** "Buy 50 cases of Brand X in November $\to$ get ₹15/case cash discount; buy 100 cases $\to$ get ₹30/case."
  - **Kicker & Growth Incentives:** "Achieve 12% YoY growth $\to$ get ₹25/case additional payout."
  - **Display / Visibility Reimbursements:** "Install end-cap banner in top 20 outlets $\to$ claim ₹1,500 per store upon photo proof."
  - **Secondary Discount Pass-Through:** "Pass 4% discount to retailers on bill $\to$ brand will reimburse via credit note."

### 1.2 The Multi-Lakh Profit Bleed for Distributors
- Distributors pass these discounts to retailers upfront on invoices or in cash to preserve customer relationships.
- But reclaiming that money from the manufacturer is manual chaos:
  - Brand Territory Sales Officers (TSOs) broadcast scheme circulars as blurry WhatsApp PDFs or photos.
  - Sales reps make verbal WhatsApp commitments ("Sharmaji ko 2 extra case de do display ka, claim daal denge").
  - Transporter delivery receipts (lorry receipts/LRs) and retailer signature chits pile up in paper boxes.
  - At month end, an accountant manually tallies thousands of invoice lines against expired scheme circulars.
- **The Result:** 15% to 30% of eligible claims are rejected by brands due to missed filing deadlines, slab calculation errors, missing delivery photos, or lack of proof.
- **Economic Loss:** Indian distributors operate on razor-thin 3% to 5% gross margins. Losing 1.5% of turnover to unclaimed or rejected brand schemes wipes out **30% to 50% of their annual net profit**.

### 1.3 Why Daava Wins the Hackathon
1. **Solves the Hard Problem, Not the Toy Problem:** It is not a chatbot that answers FAQs. It is an agent that audits sales records against messy scheme circulars, recovers real rupees, and defends distributor margins.
2. **Proactive Recovery, Not Reactive Auditing:** Most tools wait for a user to type in a claim. Daava continuously watches ERP sales ledgers and incoming WhatsApp messages to say: *"You sold 52 cases of Good Day 120g this week. Under the Diwali Mega Slab, you are eligible for ₹1,040 cash discount, but you haven't filed for it yet. Here is the draft claim with invoice citations."*
3. **Deep, Meaningful SIE Primitives:** Combines OCR, Whisper audio transcription, zero-shot entity extraction, hybrid search, cross-encoder reranking, and outbound safety guardrails.
4. **Deterministic Financial Math:** Arithmetic is 100% deterministic code. The LLM never invents a rupee figure.
5. **Real WhatsApp Integration via Kapso:** Ingests live WhatsApp voice notes and photos from field reps, while preserving a fail-safe UI simulator for live judging.

---

## 2. In-Depth Competitor Reassessment

| Competitor | Orientation | Target User | Ingestion Capability | Workflow Focus | Core Limitation | Daava's Winning Edge |
|---|---|---|---|---|---|---|
| **VipraTech** | **Brand-Side** (Manufacturer) | Brand Sales Finance & Commercial Teams | Scanned claim sheets, Excel templates | Audits distributor claims, detects duplicate claims and over-claims, issues credit notes | Built to protect the **manufacturer's treasury** by finding reasons to reject or reduce distributor claims. Does not work for distributors. | **Distributor-Side Advocate:** Daava works for the distributor to maximize eligible recovery, uncover missed schemes, and construct airtight proof before submission. |
| **Wipro Promax Auto Claims** | **Brand-Side** (Enterprise CPG) | Global Brand HQ Finance (Nestlé, Unilever) | EDI feeds, enterprise ERP claims | Enterprise TPM settlement, financial deductions clearing | Multi-million dollar enterprise software requiring clean ERP APIs. Completely blind to messy WhatsApp voice notes, paper circulars, and local trade chits. | **Indian Ground Reality:** Ingests physical paper photos, Hindi voice notes, and WhatsApp threads without enterprise IT prerequisites. |
| **Bizom Distributor Claims** | **Brand-Side** (Secondary DMS) | FMCG Brand Field Force | Structured Bizom DMS database | Generates claims from transactions already punched into Bizom | Only works if the distributor uses Bizom's proprietary DMS. Incapable of parsing external circular PDFs, informal rep agreements, or third-party ERPs (Tally, Busy). | **DMS-Agnostic Multimodal Ingestion:** Ingests standard Tally/Busy CSV exports, unstructured PDFs, and WhatsApp media. |
| **BeatRoute** | **Brand-Side** (Retail Execution) | Brand Field Reps | Store visit app photos, secondary sales data | Outlet-level scheme execution and display tracking | A field rep monitoring app. Does not reconcile distributor ledger transactions against brand scheme slabs. | **Financial Reconciliation & Entitlement Recovery:** Deep mathematical slab validation and claim dossier compilation. |

---

## 3. Superlinked SIE Live Serverless Model Matrix

Verified against `superlinked.com/models` and `console.superlinked.com`:

| Primitive | Function | Model ID | Deployment | Input Type | Output Type | Role in Daava |
|---|---|---|---|---|---|---|
| `extract` | Speech Transcription | `openai/whisper-large-v3-turbo` | **Serverless** | Audio (`.ogg`, `.mp3`) | Text Transcript | Transcribes field rep WhatsApp voice notes in Hindi/Hinglish. |
| `extract` | Document & PDF OCR | `docling` (or `zai-org/GLM-OCR`) | **Serverless** | PDF / Image | Markdown & Layout Tree | Parses messy brand circular PDFs and delivery challan photos, preserving tables and slabs. |
| `extract` | Zero-Shot NER | `urchade/gliner_multi-v2.1` | **Serverless** | Text / OCR | Typed Entities | Extracts scheme slabs, SKU names, discount rates, dates, and amounts without retraining. |
| `encode` | Hybrid Search | `BAAI/bge-m3` | **Serverless** | Text | Dense (1024-dim) + Sparse | Encodes colloquial trade terms ("Bourbon 120g peti") and ERP master catalog items. |
| `score` | Cross-Encoder Rerank | `Qwen/Qwen3-Reranker-4B` (or `0.6B`) | **Serverless** | Query + Item Candidates | Relevance Score & Rank | Scores candidate SKU and dealer matches with calibrated confidence. |
| `generate` | Outbound Safety Guard | `Qwen/Qwen3Guard-4B` | **Serverless** | Message Text | Safe / Unsafe Verdict | Screens every automated WhatsApp message before sending to reps or distributors. |
| `generate` | Structured Reasoning | `Qwen/Qwen3.5-4B` (OpenAI format) | **Serverless** / Frontier | Prompt + JSON Schema | Validated JSON | Formulates structured audit explanations in Hindi and English. |

*Note on BGE-Reranker-v2-m3 and PaddleOCR-VL-1.5:* As verified, both are flagged as "Run in your cloud" on the public catalog. Daava uses `Qwen/Qwen3-Reranker-4B` (Serverless) and `docling` / `zai-org/GLM-OCR` (Serverless) to ensure 100% cloud execution without local GPU dependencies.

---

## 4. Kapso WhatsApp Integration Architecture

### 4.1 Real-Time WhatsApp Capabilities
Kapso bridges Meta's WhatsApp Cloud API and AI agent workflows:
1. **Inbound Webhook (`whatsapp.message.received`):**
   - Receives incoming texts, voice notes, photos, and document attachments with signature verification (`X-Webhook-Event`).
   - Media files (audio voice notes, invoice camera shots) are downloaded via Kapso's media endpoint (`GET /v24.0/{media_id}`).
2. **Outbound Messaging (`POST /v24.0/{phone_number_id}/messages`):**
   - Sends clarification requests and claim notifications in Hindi and English.
   - Every outbound message passes through `Qwen/Qwen3Guard-4B` before hitting the Kapso API.
3. **Dual-Mode Operational Architecture:**
   - **Production Mode:** Live Kapso webhook connected to your registered WhatsApp number.
   - **Simulator Mode:** An embedded, interactive WhatsApp Web simulator on the Daava web dashboard that mirrors the exact same JSON webhook payloads. This guarantees that if phone connectivity or Meta API rate-limits fluctuate during the 3-minute hackathon evaluation, the live demo never fails.

---

## 5. End-to-End Daava Execution Workflow

```mermaid
flowchart TD
    A["1. Brand Scheme Circular (PDF/Photo)"] --> B["SIE Docling / GLM-OCR"]
    B --> C["SIE GLiNER Zero-Shot Extraction"]
    C --> D["Structured Scheme Rule Model (Slabs, Dates, SKUs, Payouts)"]

    E["2. ERP Sales Ledger (CSV) & Invoices"] --> F["Transaction Stream (Date, SKU, Qty, Amount)"]
    G["3. Field Rep WhatsApp Voice Note / Chit"] --> H["SIE Whisper Turbo / Kapso Ingestion"]
    H --> I["Colloquial Terms ('Bourbon 120g peti')"]

    I --> J["SIE BGE-M3 Dense + Sparse Retrieval"]
    D --> J
    F --> J
    J --> K["SIE Qwen3 Reranker (Cross-Encoder Matching)"]
    K --> L{"Confidence >= 0.75?"}

    L -->|No: Ambiguous| M["SIE Qwen3Guard -> Kapso WhatsApp Query (Hindi/English)"]
    L -->|Yes: Matched| N["Deterministic Rules Engine"]

    N --> O{"Rule Check: R-101 Date Valid? R-102 Volume Met? R-103 Not Duplicate?"}
    O -->|Held / Ineligible| P["Audit Log: Violation Cited (e.g. Expired 15-Nov)"]
    O -->|Eligible Entitlement Found| Q["Deterministic INR Payout Math (Zero Hallucination)"]

    Q --> R["Claim Dossier Assembly with Full Invoice Citation"]
    R --> S["Human-in-the-Loop Review Queue (Distributor Principal)"]
    S -->|One-Click Approve| T["Export Audit-Ready JSON & Generate Debit Note"]
```
