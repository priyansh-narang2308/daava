# System Architecture: Daava

**Product:** Daava (Multimodal Trade Promotion & Scheme Claim Recovery Agent)  
**Track:** Track 1 (Agentic Businesses in India)  
**Target:** Infer-a-Thon 2026  

---

## 1. High-Level Architecture Overview

Daava ingests unstructured, multi-format, bilingual trade communications from WhatsApp, paper circulars, and ERP records, processes them through Superlinked SIE specialist models, validates claims against deterministic business rules, and outputs verified claim packages and guarded responses.

```mermaid
flowchart TD
    subgraph Ingestion ["1. Multimodal Ingestion Layer"]
        IN1["WhatsApp Text (Hinglish/Hindi/English)"]
        IN2["Audio Voice Notes (.ogg/.m4a/.mp3)"]
        IN3["Scanned Paper Photos (.png/.jpg)"]
        IN4["PDF Circulars & Invoices"]
        IN5["ERP Sales Ledger (.csv)"]
    end

    subgraph Perception ["2. SIE Specialist Inference Layer"]
        ASR["Whisper Turbo (Audio Transcription)"]
        OCR["PaddleOCR-VL / Docling (Document OCR)"]
        NER["GLiNER Multi (Zero-Shot Entity Extraction)"]
        EMB["BGE-M3 (Dense & Sparse Hybrid Embedding)"]
        RERANK["BGE Reranker v2 M3 (Cross-Encoder Scoring)"]
        GUARD["Qwen3Guard (Outbound Message Validation)"]
    end

    subgraph Resolution ["3. Entity & Master Catalog Resolution"]
        CAT["Master ERP Catalog & Dealer Registry"]
        FUZZY["Hybrid Semantic & Lexical Matcher"]
        CONF["Confidence & Abstention Evaluator"]
    end

    subgraph Logic ["4. Deterministic Business Rules Engine"]
        WINDOW["Date Window Validator (R-101)"]
        SLAB["Volume Slab & Rate Engine (R-102)"]
        DUP["Duplicate Claim Detector (R-103)"]
        MATH["Deterministic INR Calculation (R-104)"]
    end

    subgraph Governance ["5. Safety, Approval & Execution"]
        GATE["Human-in-the-Loop Approval Gate"]
        OUT_GUARD["Guardrail Screening"]
        PERSIST["Audit Log & Claim Ledger (PostgreSQL)"]
        NOTIFY["WhatsApp Responder (Bilingual)"]
        JSON_EXP["Structured Claim Dossier JSON"]
    end

    IN1 --> NER
    IN2 --> ASR --> NER
    IN3 --> OCR --> NER
    IN4 --> OCR --> NER
    IN5 --> CAT

    NER --> FUZZY
    CAT --> FUZZY
    EMB --> FUZZY
    FUZZY --> RERANK --> CONF

    CONF -->|Confidence >= 0.75| SLAB
    CONF -->|Confidence < 0.75| NOTIFY

    SLAB --> WINDOW --> DUP --> MATH
    MATH --> GATE
    GATE -->|Approved| PERSIST
    GATE -->|Approved| JSON_EXP
    GATE -->|Feedback/Rejection| NOTIFY
    NOTIFY --> GUARD --> OUT_GUARD
```

---

## 2. Component Specifications

### 2.1 Multimodal Ingestion Engine
- **Text & WhatsApp Parser:** Normalizes informal Romanized Hindi (Hinglish), Devanagari script, and colloquial Indian trade phrasing (e.g., "peti", "khoka", "hazaar", "lakh", "kaat ke dena").
- **Voice Note Processor:** Routes raw audio files (`.ogg`, `.mp3`) through speech transcription to obtain bilingual transcripts with timing tokens.
- **Document & Image Parser:** Preprocesses camera phone photographs of delivery challans, handwritten chits, and distributor scheme notices. Uses `docling` for structured multi-page PDFs and `PaddleOCR-VL-1.5` for table and receipt parsing.

### 2.2 Superlinked SIE Inference Layer
- **Entity Extraction (`extract`):** `urchade/gliner_multi-v2.1` extracts domain-specific entities:
  - `scheme_name`, `target_sku`, `volume_slab`, `discount_rate`, `dealer_name`, `invoice_no`, `date`, `amount`.
- **Hybrid Matching (`encode`):** `BAAI/bge-m3` produces dense (1024-dim) and sparse lexical vectors for both colloquial queries and ERP catalog items.
- **Reranking (`score`):** `BAAI/bge-reranker-v2-m3` computes cross-attention relevance scores between the informal reference and candidate catalog entries.
- **Safety Screening (`generate`):** `Qwen/Qwen3Guard` verifies all outbound automated communications to ensure no offensive language, incorrect financial promises, or leaked internal margins.

### 2.3 Catalog Resolution & Abstention Engine
- Evaluates candidate matches using a two-stage filter:
  1. Dense + Sparse Hybrid Search retrieves top 10 SKU/Dealer candidates.
  2. Cross-Encoder scores candidates.
- **Abstention Policy:**
  - If Top Match Score $\ge 0.75$ and Margin Over Second Match $\ge 0.15$: **Accept Match**.
  - If Top Match Score $< 0.75$ or Margin $< 0.15$: **Abstain and Query User**.
  - The agent never guesses a product or dealer ID when ambiguous.

### 2.4 Deterministic Business Rules Engine
All monetary calculations and eligibility validations are executed in pure Python rules, completely decoupled from LLM stochastic generation:
- **Rule R-101 (Eligibility Window):** $\text{Scheme Start Date} \le \text{Invoice Date} \le \text{Scheme End Date}$.
- **Rule R-102 (Volume Tier Evaluation):** Evaluates total invoiced units against tiered thresholds ($50\text{ cases} \to \text{₹}15/\text{case}$; $100\text{ cases} \to \text{₹}25/\text{case}$).
- **Rule R-103 (Duplicate Prevention):** Checks invoice number and SKU hash against existing claim database to prevent double-claiming.
- **Rule R-104 (Audit Calculation):** $\text{Claim Amount} = \sum (\text{Eligible Units} \times \text{Slab Rate}) + \text{Applicable GST}$.

### 2.5 Human-in-the-Loop & Approval Gate
- Transactions that commit money or generate formal credit/debit notes transition to `PENDING_HUMAN_APPROVAL`.
- The distributor principal or chief accountant reviews the claim dossier, matched proofs, and mathematical derivation.
- One-click actions: `APPROVE`, `MODIFY`, or `REJECT with Note`.

---

## 3. Technology Stack & Directory Structure

```
inferathon/
├── starter_kit/                  # Reusable foundation modules
│   ├── agent.py                 # Core agent loop and state machine
│   ├── sie.py                   # SIE Client wrapper with telemetry
│   ├── india.py                 # Indian trade entities, currency, PII
│   ├── retrieval.py             # Hybrid search and cross-encoder rerank
│   ├── approvals.py             # Human approval gate and audit trail
│   ├── server.py                # FastAPI backend endpoints
│   └── tests/                   # 29 verified unit and integration tests
├── apps/daava/                  # Daava Product Implementation
│   ├── backend/
│   │   ├── ingestion/           # WhatsApp, audio, OCR, and PDF handlers
│   │   ├── sie_inference/       # Extraction, matching, and guard pipelines
│   │   ├── rules/               # Deterministic trade scheme rules engine
│   │   └── api/                 # FastAPI REST and webhook endpoints
│   ├── frontend/                # Next.js / Tailwind enterprise distributor dashboard
│   └── data/                    # Synthetic distributor catalogs, circulars, and invoices
└── docs/                        # Architectural, traceability, and demo records
```
