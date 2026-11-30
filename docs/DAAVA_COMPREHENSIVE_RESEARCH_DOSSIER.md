# Daava: Comprehensive Technical Research & Competitive Dossier

**Project:** Daava (Distributor-Side Proactive Trade-Entitlement Recovery Agent)  
**Track:** Track 1: Agentic Businesses in India (Infer-a-Thon 2026, Superlinked × Geek Room)  
**Date:** November 30, 2026  
**Status:** Comprehensive Pre-Build Research & Dependency Audit

---

## Executive Summary of Findings

1. **Superlinked SIE Serverless Catalog Confirmed:**
   - Serverless Models Verified: `openai/whisper-large-v3-turbo` (ASR), `zai-org/GLM-OCR` & `lightonai/LightOnOCR-2-1B` & `docling` (OCR/Doc parsing), `urchade/gliner_multi-v2.1` (NER), `BAAI/bge-m3` (Hybrid Dense + Sparse Embeddings), `Qwen/Qwen3-Reranker-0.6B` & `Qwen/Qwen3-Reranker-4B` (Reranking), `Qwen/Qwen3Guard-Gen-4B` (Safety Guardrail), `tencent/Hy-MT2-1.8B` (Translation), and `Qwen/Qwen3.5-4B` / `zai-org/GLM-5.3-Flash` (Tool Calling / Structured Output).
   - Deployment Status Correction: `PaddlePaddle/PaddleOCR-VL-1.5` and `BAAI/bge-reranker-v2-m3` are strictly **"Run in your cloud" (Self-hosted)** in the official catalog. Daava avoids them on Serverless paths and uses `zai-org/GLM-OCR` / `docling` and `Qwen/Qwen3-Reranker-4B`.
   - Tool Calling Protocol: Handled via standard OpenAI-compatible completions endpoint (`https://api.superlinked.com/v1/chat/completions`) supporting standard tool schemas (`type: "function"`).
   - Superlinked Core Thesis: Published by Daniel Svonava (October 16, 2026): A "fleet of specialized small models" achieves ~98% of frontier LLM quality at ~3% of the cost. Using a single frontier model for perception, extraction, search, and guardrails violates the design intent of SIE.

2. **Kapso WhatsApp Integration Architecture Confirmed:**
   - Webhook Distinction: Platform Webhooks (`/platform/webhooks`) are scoped project-wide for infrastructure lifecycle events (`whatsapp.phone_number.created`, `workflow.execution.handoff`) and **never** receive messages. Message Webhooks must be configured per phone number (`/whatsapp/phone_numbers/{id}/webhooks`) subscribing to `whatsapp.message.received`.
   - Security: Signed with HMAC-SHA256 in `X-Webhook-Signature` as a raw hex string (without `sha256=` prefix). Verification requires the raw request body bytes and constant-time comparison (`crypto.timingSafeEqual` / `hmac.compare_digest`).
   - Deduplication & Idempotency: Handled via `X-Idempotency-Key` header.
   - Buffering: Supports debounce windows (1–60s) delivering batched envelopes (`batch: true`, `data: [...]`) with `X-Webhook-Batch: true`.
   - Media Expiry: Meta CDN temporary URLs expire in 5 minutes; Kapso-hosted authenticated URLs expire in 4 minutes (`download_url_expires_at`). Voice notes arrive as `.ogg` with OPUS codecs (`audio/ogg; codecs=opus`) and include automatic transcription in `message.kapso.transcript`.
   - Outbound API: `POST https://api.kapso.ai/meta/whatsapp/v24.0/{phone_number_id}/messages` with `X-API-Key`. Unsolicited messaging outside the 24-hour service window requires pre-approved Meta templates; inside the window, free-form text and media are permitted.

3. **Competitive Landscape & Defensibility Grounded:**
   - Existing Players: VipraTech, Wipro Promax, Bizom (Mobisy), FieldAssist (FieldDNA), BeatRoute, and Botree Software.
   - The Honest Distinction: Most commercial platforms are **brand-side (manufacturer) software** built to protect brand treasuries, audit deductions, detect distributor over-claims, and manage corporate TPM budgets. VipraTech offers a distributor recovery lookup register, but it requires structured claim sheets and portal inputs.
   - None of the commercial players operate an autonomous tool-calling investigation agent that crawls unstructured ERP sales ledgers, ingests blurry WhatsApp circular PDFs, transcribes colloquial Hindi voice notes from sales reps, calculates deterministic entitlements across multiple competing brands, and constructs an evidence-backed claim dossier for human approval.

---

## 1. Superlinked SIE: Exhaustive Model Matrix & Specifications

### 1.1 Verified Serverless Model Directory

| Primitive                                | Model ID                        | Primary Task                                                    | Context Length | Benchmark / Quality                                  | Pricing (Serverless)                                | Serverless Status        |
| ---------------------------------------- | ------------------------------- | --------------------------------------------------------------- | -------------- | ---------------------------------------------------- | --------------------------------------------------- | ------------------------ |
| **Speech-to-Text** (`/extract`)          | `openai/whisper-large-v3-turbo` | Audio & voice note transcription (Hindi, English, Hinglish)     | 30s chunks     | 1.7% WER (LibriSpeech)                               | ~$0.00276 / audio minute                            | **CONFIRMED SERVERLESS** |
| **Doc Vision / OCR** (`/extract`)        | `zai-org/GLM-OCR`               | Scanned paper documents, receipts, delivery challans            | 8k tokens      | 71.0%–73.8% (olmOCR-Bench)                           | ~$0.25 / 1,000 images                               | **CONFIRMED SERVERLESS** |
| **Doc Parsing** (`/extract`)             | `docling`                       | Multi-page PDF circulars to structured Markdown                 | Multi-page     | High layout fidelity                                 | ~$0.20 / 1,000 pages                                | **CONFIRMED SERVERLESS** |
| **Alternative OCR** (`/extract`)         | `lightonai/LightOnOCR-2-1B`     | VLM-based document layout and table parsing                     | 4k tokens      | Layout-aware vision text                             | ~$0.20 / 1,000 images                               | **CONFIRMED SERVERLESS** |
| **Entity Extraction** (`/extract`)       | `urchade/gliner_multi-v2.1`     | Zero-shot multilingual Named Entity Recognition                 | 512 tokens     | High zero-shot F1 across languages                   | ~$0.186 per 1M tokens                               | **CONFIRMED SERVERLESS** |
| **Hybrid Embeddings** (`/encode`)        | `BAAI/bge-m3`                   | Dense (1024-d) + Learned-Sparse + Multi-Vector (ColBERT)        | 8,192 tokens   | State of the art multilingual retrieval (100+ langs) | ~$0.0408 per 1M tokens                              | **CONFIRMED SERVERLESS** |
| **Reranker Small** (`/score`)            | `Qwen/Qwen3-Reranker-0.6B`      | Cross-encoder passage and catalogue scoring                     | 32,768 tokens  | 596M params; generative logit scoring                | ~$0.017 per 1M tokens                               | **CONFIRMED SERVERLESS** |
| **Reranker Large** (`/score`)            | `Qwen/Qwen3-Reranker-4B`        | High-precision cross-encoder reranking                          | 32,768 tokens  | 4.0B params; ~55ms latency                           | ~$0.0425 per 1M tokens                              | **CONFIRMED SERVERLESS** |
| **Safety Guardrail** (`/generate`)       | `Qwen/Qwen3Guard-Gen-4B`        | Outbound safety, compliance, and PII screening                  | 8,192 tokens   | 82.7% F1 on safety benchmarks                        | ~$0.05 / 1M in, $0.75 / 1M out ($24.39 / 1M checks) | **CONFIRMED SERVERLESS** |
| **Structured Gen / Agent** (`/generate`) | `Qwen/Qwen3.5-4B`               | Tool calling, schema-valid JSON, reasoning                      | 32,768 tokens  | Native tool-use support                              | ~$0.20 / 1M in, $0.60 / 1M out                      | **CONFIRMED SERVERLESS** |
| **Fast Tool-Calling** (`/generate`)      | `zai-org/GLM-5.3-Flash`         | Fast function calling and reasoning                             | 128k tokens    | High coding and tool-calling execution               | ~$0.15 / 1M in, $0.50 / 1M out                      | **CONFIRMED SERVERLESS** |
| **Translation** (`/generate`)            | `tencent/Hy-MT2-1.8B`           | Multilingual text translation (Hindi $\leftrightarrow$ English) | 2,048 tokens   | High BLEU translation quality                        | ~$0.10 per 1M tokens                                | **CONFIRMED SERVERLESS** |

### 1.2 Models Excluded from Serverless Execution

| Model ID                        | Primitive  | Listed Capability                     | Catalog Deployment Status | Daava Strategy                                                         |
| ------------------------------- | ---------- | ------------------------------------- | ------------------------- | ---------------------------------------------------------------------- |
| `PaddlePaddle/PaddleOCR-VL-1.5` | `/extract` | OCR & Table Extraction (959M params)  | **Run in your cloud**     | **Excluded from Serverless.** Use `zai-org/GLM-OCR` and `docling`.     |
| `BAAI/bge-reranker-v2-m3`       | `/score`   | Cross-Encoder Reranking (568M params) | **Run in your cloud**     | **Excluded from Serverless.** Use `Qwen/Qwen3-Reranker-4B` and `0.6B`. |

### 1.3 SDK Invocations by Primitive

#### 1. Ingestion & Reranking (`sie_sdk.SIEClient`)

```python
from sie_sdk import SIEClient

client = SIEClient(
    base_url="https://api.superlinked.com",
    api_key=os.environ.get("SIE_API_KEY", ""),
    timeout_s=60
)

# 1. Speech Transcription
transcript = client.extract(
    model="openai/whisper-large-v3-turbo",
    data={"audio": audio_bytes, "format": "ogg"}
)

# 2. Document OCR
ocr_result = client.extract(
    model="zai-org/GLM-OCR",
    data={"image": image_bytes}
)

# 3. Dense & Sparse Hybrid Embedding
embeddings = client.encode(
    model="BAAI/bge-m3",
    items=[{"id": "sku_101", "text": "Britannia Good Day Butter 120g"}],
    return_sparse=True
)

# 4. Cross-Encoder Reranking
candidates = [
    {"id": "sku_101", "text": "Britannia Good Day Butter 120g"},
    {"id": "sku_102", "text": "Britannia Good Day Cashew 120g"},
    {"id": "sku_103", "text": "Britannia Marie Gold 250g"}
]
ranked = client.score(
    model="Qwen/Qwen3-Reranker-4B",
    query={"text": "Good Day makkhan biscuit chota pack"},
    items=candidates
)
```

#### 2. Agent Reasoning & Tool Calling (OpenAI-Compatible Endpoint)

```python
import json
from openai import OpenAI

# SIE exposes an OpenAI-compatible /v1 endpoint for text generation and tool calling
sie_agent = OpenAI(
    base_url="https://api.superlinked.com/v1",
    api_key=os.environ.get("SIE_API_KEY", "")
)

tools = [
    {
        "type": "function",
        "function": {
            "name": "query_sales_ledger",
            "description": "Fetch sales invoices for a specific SKU and date range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku_id": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"}
                },
                "required": ["sku_id", "start_date", "end_date"]
            }
        }
    }
]

response = sie_agent.chat.completions.create(
    model="Qwen/Qwen3.5-4B",
    messages=[{"role": "user", "content": "Check if we have sales for Good Day in November 2026."}],
    tools=tools
)

# Handle tool call response
message = response.choices[0].message
if message.tool_calls:
    tool_call = message.tool_calls[0]
    func_name = tool_call.function.name
    args = json.loads(tool_call.function.arguments)
```

#### 3. Outbound Message Guardrails (`Qwen/Qwen3Guard-Gen-4B`)

```python
def screen_outbound_message(client: SIEClient, message_text: str) -> bool:
    """
    Screens outbound messages through Qwen3Guard.
    Fails closed: if the call fails or returns an unsafe verdict, returns False.
    """
    try:
        verdict = client.generate(
            model="Qwen/Qwen3Guard-Gen-4B",
            prompt=f"Audit this automated business WhatsApp message for safety, offensive language, or false financial commitments:\n\n{message_text}"
        )
        # Parse verdict: safe vs unsafe
        content = verdict.get("text", "").lower()
        if "unsafe" in content or "violation" in content:
            return False
        return True
    except Exception:
        # Strict fail-safe policy
        return False
```

---

## 2. Kapso WhatsApp Cloud API: Deep Technical Architecture

### 2.1 The Critical Webhook Distinction

Kapso operates two distinct webhook tiers:

1. **Platform / Project Webhooks (`/platform/webhooks`):**
   - Configured globally for the project under Dashboard $\to$ Integrations $\to$ Webhooks $\to$ Platform webhooks.
   - Dispatches lifecycle and infrastructure events:
     - `whatsapp.phone_number.created`, `whatsapp.phone_number.disconnected`, `whatsapp.phone_number.reconnected`
     - `whatsapp.account.disabled`, `whatsapp.account.restricted`
     - `workflow.execution.handoff`, `workflow.execution.failed`
     - `kapso_agent.run.approval_required`, `kapso_agent.run.completed`
   - **MUST NOT** be used to receive WhatsApp messages.
2. **Phone Number Webhooks (`/whatsapp/phone_numbers/{phone_number_id}/webhooks`):**
   - Configured per individual connected WhatsApp phone number.
   - Dispatches conversation and messaging events:
     - `whatsapp.message.received`: Incoming customer message.
     - `whatsapp.message.sent`: Outbound message sent to WhatsApp.
     - `whatsapp.message.delivered`: Delivered to recipient device.
     - `whatsapp.message.read`: Read by recipient.
     - `whatsapp.message.failed`: Delivery failed.

### 2.2 Security & Signature Verification

All incoming webhooks are cryptographically signed using HMAC-SHA256:

- Signature Header: `X-Webhook-Signature` contains a raw hex string **without** any `sha256=` prefix.
- Event Header: `X-Webhook-Event` indicates the event type.
- Idempotency Header: `X-Idempotency-Key` provides a unique message GUID.
- **Rule:** The HMAC hash must be calculated on the raw, unparsed request body bytes. Parsing JSON and re-serializing it changes whitespace and key order, invalidating the hash.
- **Rule:** Comparison must use constant-time byte comparison (`hmac.compare_digest` in Python) to prevent timing side-channel attacks.

```python
import hmac
import hashlib

def verify_kapso_signature(raw_body_bytes: bytes, signature_header: str, secret_key: str) -> bool:
    if not signature_header or not secret_key:
        return False
    expected_hex = hmac.new(
        key=secret_key.encode("utf-8"),
        msg=raw_body_bytes,
        digestmod=hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected_hex, signature_header)
```

### 2.3 Webhook Inbound Message Payload Structure (v2)

```json
{
  "phone_number_id": "647015955153740",
  "message": {
    "id": "wamid.HBgNMTU1NTE0OTU5Nzg1FQIAERgSMDhGRjdBMDEyOTcxQzFFQkFBAA==",
    "timestamp": "1732960000",
    "from": "919876543210",
    "type": "audio",
    "audio": {
      "id": "media_aud_12345",
      "mime_type": "audio/ogg; codecs=opus",
      "voice": true
    },
    "kapso": {
      "direction": "inbound",
      "status": "received",
      "processing_status": "completed",
      "origin": "cloud_api",
      "has_media": true,
      "media_url": "https://api.kapso.ai/files/v1/projects/proj_abc/audio_123.ogg",
      "transcript": {
        "text": "Bhaiya Good Day biscuit pe jo Diwali ka 50 peti wala scheme tha, uska invoice bhej diya hai, check kar lo."
      },
      "content": "Bhaiya Good Day biscuit pe jo Diwali ka 50 peti wala scheme tha, uska invoice bhej diya hai, check kar lo."
    }
  },
  "conversation": {
    "id": "conv_998877",
    "contact_name": "Ramesh TSO Britannia",
    "phone_number": "+919876543210",
    "phone_number_id": "647015955153740",
    "status": "active"
  },
  "is_new_conversation": false
}
```

### 2.4 Media Handling & Expiry

- Meta CDN Temporary URL (`url`): Valid for **5 minutes**.
- Kapso Authenticated URL (`download_url`): Valid for **4 minutes** (`download_url_expires_at`). Authentication is baked into the security token in the query string (`https://api.kapso.ai/meta/whatsapp/media_download?token=...`).
- Voice Note Format: WhatsApp voice notes arrive as `.ogg` files with the OPUS codec (`audio/ogg; codecs=opus`).
- Built-in Transcription: Kapso automatically populates `message.kapso.transcript` when audio processing is active.

### 2.5 Outbound Messaging Specifications

- Endpoint: `POST https://api.kapso.ai/meta/whatsapp/v24.0/{phone_number_id}/messages`
- Headers: `X-API-Key: YOUR_KAPSO_API_KEY`, `Content-Type: application/json`
- 24-Hour Service Window:
  - If a rep messages the distributor number, a 24-hour service window opens. Inside this window, free-form text and media messages can be sent.
  - Outside the window, only Meta-approved templates can be sent. Sending free-form text returns error `131047`.
- Rate Limits: Free plan allows 100 requests/minute (burst: 5 req/sec). Pro allows 2,000 req/min.

---

## 3. Indian FMCG Trade Promotions: Ground Reality & Competitor Deep-Dive

### 3.1 The Indian FMCG Trade Reality

1. **Distributor Margin Reality:**
   - Independent FMCG distributors operate on gross margins of 3% to 6%.
   - Net operating margin is typically 1.5% to 2.5% after warehousing, credit risk, vehicle fuel, and salesman commissions.
2. **The Scheme Economy:**
   - Trade schemes and manufacturer promotional discounts account for **1.5% to 3.0% of total distributor turnover**.
   - If a distributor earns ₹1 crore in monthly turnover, trade scheme payouts amount to ₹1.5 lakh to ₹3 lakh per month.
   - If a distributor fails to recover these claims from the manufacturer, it erodes **30% to 50% of their net annual profit**.
3. **Why Claims Bleed (15% to 30% Unclaimed or Rejected):**
   - **Fragmented Circular Ingestion:** Brand Territory Sales Officers (TSOs) broadcast scheme circulars as blurry WhatsApp photos, multi-page PDFs, or verbal voice notes.
   - **Colloquial Mismatch:** Field reps use local trade jargon ("Good Day chota packet", "peti", "khoka", "120g butter") that does not match official ERP SKU codes (e.g., `SKU-BRIT-GD-BUT-120G-48PKT`).
   - **Verbal Commitments:** TSOs promise verbal discounts to hit quarterly targets ("Sharmaji ko 2 extra case de do display ka, claim daal denge") without official circular documentation.
   - **Proof Reconciliation Deficit:** Claims require secondary retailer invoices, lorry receipts (LR), and display photographs. Gathering these manually takes 45–90 days, causing claims to miss brand filing deadlines (typically 15 to 30 days post-month end).

### 3.2 Deep Competitor Analysis

| Competitor                           | Primary Orientation               | Target Customer                            | Ingestion Capabilities                                                    | Scheme Capabilities                                                                                 | Key Limitation                                                                                                                                                                                        | Daava's Defensible Position                                                                                                                                              |
| ------------------------------------ | --------------------------------- | ------------------------------------------ | ------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **VipraTech** (VipraTech Labs)       | **Brand-Side** (Sales Finance)    | FMCG Brand Commercial & Audit Teams        | Structured Excel claim sheets, scanned PDF claim lists, retailer receipts | Validates distributor scheme claims, returns, displays, and rate differences against brand policies | Built to safeguard the **brand's treasury** by finding discrepancies, duplicates, and over-claims to cut credit notes. Has a basic distributor recovery tracker, but requires structured claim forms. | **Distributor Advocate:** Acts on behalf of the distributor to uncover earned but unfiled entitlements. Ingests messy WhatsApp audio, camera chits, and raw ERP ledgers. |
| **Wipro Promax** (Auto Claims)       | **Brand-Side** (Enterprise CPG)   | Global Brand HQ Finance (Nestlé, Unilever) | EDI feeds, enterprise ERP interfaces (SAP, Oracle)                        | Enterprise Trade Promotion Management (TPM) and Trade Promotion Optimization (TPO)                  | Multi-million dollar enterprise software requiring clean ERP APIs. Completely blind to local Indian trade reality (WhatsApp voice notes, paper circulars).                                            | **Grassroots Trade Focus:** Zero IT integration overhead for distributors; processes raw Tally/Busy CSV exports and WhatsApp media.                                      |
| **Bizom** (Mobisy Technologies)      | **Brand-Side** (Secondary DMS)    | Brand Field Force & Networked Outlets      | Structured Bizom DMS database transactions                                | Auto-generates scheme and damage claims from punched secondary sales                                | Only functions if both brand and distributor run on Bizom's proprietary DMS. Incapable of parsing external circular PDFs or informal WhatsApp agreements.                                             | **DMS-Agnostic Multimodal Agent:** Works across any brand (HUL, Britannia, Dabur, ITC) without requiring distributors to replace their existing accounting software.     |
| **FieldAssist** (FAi DMS / FieldDNA) | **Brand-Side** (Sales Automation) | Brand Sales Leadership & Field Reps        | Field rep app inputs, distributor orders                                  | Auto-quarantines damaged stock, routes approvals through ASM $\to$ RM $\to$ HQ Finance              | A sales force automation (SFA) tool focused on field rep monitoring and order punching. Does not audit distributor purchase/sales ledgers against external scheme circulars.                          | **Entitlement Discovery Engine:** Crawls distributor ERP ledgers to actively surface unclaimed schemes that field reps forgot to file.                                   |
| **BeatRoute**                        | **Brand-Side** (Retail Execution) | Brand Sales Operations                     | Retail visit photos, primary/secondary orders                             | Validates scheme execution for transactions punched inside BeatRoute                                | Proprietary closed-loop platform. Does not perform cross-brand scheme reconciliation against independent ERP accounting ledgers.                                                                      | **Cross-Brand Auditability:** Reconciles multiple competing brands simultaneously with deterministic rupee calculations and complete invoice citation.                   |
| **Botree Software**                  | **Brand/Distributor DMS**         | Enterprise FMCG Supply Chains              | Structured DMS transactions                                               | Standardized distributor billing and scheme pass-through                                            | Rigid transactional DMS. Lacks AI perception, voice transcription, zero-shot entity extraction, and conversational rep follow-ups.                                                                    | **Agentic Evidence Reconstruction:** Reconstructs missing proof by automatically querying field reps in Hindi/English over WhatsApp.                                     |

---

## 4. Agentic Architecture: Tool-Using Investigation Loop

Instead of a linear, brittle pipeline (OCR $\to$ JSON $\to$ Claim), Daava operates as an autonomous **tool-using investigation agent**.

```mermaid
flowchart TD
    subgraph Trigger ["1. Continuous Observation"]
        T1["ERP Sales Ledger Ingestion (CSV)"]
        T2["Brand Scheme Circular Ingestion (PDF/Photo)"]
        T3["Field Rep WhatsApp Stream (Text/Voice/Image)"]
    end

    subgraph AgentLoop ["2. Autonomous Agent Investigation Loop"]
        PLAN["Investigation Planner (SIE Qwen3.5-4B / GLM-5.3-Flash)"]

        TOOL1["inspect_scheme_circular"]
        TOOL2["extract_scheme_rules (SIE GLiNER / Docling)"]
        TOOL3["query_sales_ledger (ERP Invoices)"]
        TOOL4["resolve_product_reference (SIE BGE-M3 + Qwen3 Reranker)"]
        TOOL5["retrieve_invoice_evidence"]
        TOOL6["detect_duplicate_claim"]
        TOOL7["evaluate_scheme_eligibility (Deterministic Code)"]
        TOOL8["calculate_entitlement (Deterministic Code)"]
        TOOL9["request_missing_evidence (SIE Qwen3Guard -> Kapso WhatsApp)"]
        TOOL10["create_claim_dossier"]

        PLAN --> TOOL1 & TOOL2 & TOOL3 & TOOL4 & TOOL5 & TOOL6 & TOOL7 & TOOL8 & TOOL9 & TOOL10
        TOOL1 & TOOL2 & TOOL3 & TOOL4 & TOOL5 & TOOL6 & TOOL7 & TOOL8 & TOOL9 & TOOL10 --> PLAN
    end

    subgraph Verification ["3. Deterministic Verification & Guardrails"]
        MATH["Deterministic Financial Engine (R-101 to R-104)"]
        GUARD["SIE Qwen3Guard Screening"]
    end

    subgraph Governance ["4. Human-in-the-Loop & Settlement"]
        QUEUE["Distributor Principal Approval Queue"]
        DOSSIER["Audit-Ready Claim Dossier (JSON + PDF)"]
        SETTLE["ERP Credit/Debit Note Export"]

        QUEUE -->|Approve| DOSSIER --> SETTLE
    end

    Trigger --> AgentLoop
    AgentLoop --> Verification
    Verification --> Governance
```

### 4.1 Investigation Tools Specification

1. `inspect_scheme_circular(file_id)`: Fetches circular document metadata, page count, and OCR confidence.
2. `extract_scheme_rules(file_id)`: Uses `docling` and `urchade/gliner_multi-v2.1` to extract scheme slabs, eligible SKU patterns, validity dates, payout rates, and mandatory proof types.
3. `query_sales_ledger(sku_id, start_date, end_date)`: Queries distributor purchase and sales records to calculate cumulative volumes.
4. `resolve_product_reference(colloquial_text)`: Uses `BAAI/bge-m3` hybrid search and `Qwen/Qwen3-Reranker-4B` cross-encoder reranking to map colloquial trade terms ("Good Day chota butter") to ERP master SKU records.
5. `retrieve_invoice_evidence(invoice_no)`: Fetches invoice line items, tax details, and buyer GSTIN.
6. `detect_duplicate_claim(invoice_no, scheme_id)`: Verifies whether an invoice or volume tranche has already been claimed or credited.
7. `evaluate_scheme_eligibility(scheme_id, transactions)`: Evaluates date windows (`R-101`) and volume slabs (`R-102`) using deterministic Python code.
8. `calculate_entitlement(eligible_units, slab_rate, gst_pct)`: Executes pure mathematical multiplication and tax computation (`R-104`).
9. `request_missing_evidence(rep_phone, missing_item, language)`: Formulates a clarification request, passes it through `Qwen3Guard`, and sends it via Kapso.
10. `create_claim_dossier(claim_id)`: Compiles the full evidence trail, invoice citations, slab derivations, and confidence scores into a structured dossier for human review.

### 4.2 Deterministic Financial Rules (R-101 to R-104)

All money calculations are isolated in deterministic code:

- **Rule R-101 (Date Window):**
  $$\text{Scheme Start Date} \le \text{Invoice Date} \le \text{Scheme End Date}$$
- **Rule R-102 (Volume Tier Evaluation):**
  $$\text{Tier Rate} = f(\sum \text{Billed Cases}) \quad \text{e.g., } [50 \to \text{₹}15, 100 \to \text{₹}30]$$
- **Rule R-103 (Duplicate Check):**
  $$\text{Hash}(\text{InvoiceNo} + \text{SKU} + \text{Tranche}) \notin \text{SettledClaims}$$
- **Rule R-104 (Payout Math):**
  $$\text{Claim Amount} = (\text{Eligible Units} \times \text{Tier Rate}) + \text{Applicable GST}$$

---

## 5. Mandatory Demo Scenarios & Ground Truth Expectations

| Scenario       | Title                                            | Input Format                     | Language             | Description & Test Assertions                                                                                                                                                                                                                                                                                                                    |
| -------------- | ------------------------------------------------ | -------------------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Scenario 1** | **Proactive Unclaimed Discovery**                | Circular PDF + ERP CSV Ledger    | English / Hinglish   | The agent scans November sales, detects 52 cases of Good Day 120g billed under the Diwali Mega Scheme (valid 01-Nov to 20-Nov, slab $\ge 50$ cases = ₹20/case), discovers no claim has been raised, and auto-generates a draft claim for ₹1,040 with citations to 4 invoices.                                                                    |
| **Scenario 2** | **Messy Product Alias Resolution**               | WhatsApp Voice Note (`.ogg`)     | Hindi                | Field rep sends Hindi voice note: _"Bhaiya 10 peti Marie biscuit aur 5 peti Bourbon 120g ka scheme daal dena"_. Whisper transcribes the audio, BGE-M3 retrieves candidates, and Qwen3-Reranker scores `BRIT-MARIE-250G` (0.91) and `BRIT-BOUR-120G` (0.94) above the 0.75 threshold.                                                             |
| **Scenario 3** | **Ambiguity Abstention & Clarification**         | WhatsApp Text                    | Hinglish             | Field rep writes: _"50 peti 5 wali Maggi bhej di hai claim kar lena"_. Two plausible SKUs exist: `MAGGI-MASALA-35G` (₹5 MRP) and `MAGGI-ATTA-38G` (₹5 MRP). Reranker margin is $< 0.15$. The agent refuses to guess, halts the claim, screens a clarification question through Qwen3Guard, and asks the rep over WhatsApp in Hinglish.           |
| **Scenario 4** | **Ineligible / Expired Transaction Hold**        | Camera photo of delivery challan | English              | Circular shows scheme ended on November 15. The delivery challan invoice is dated November 18. Rule `R-101` trips. The agent places the transaction on HOLD, cites the specific date violation, and logs it in the audit trail without creating a payable claim.                                                                                 |
| **Scenario 5** | **Missing Proof Reconstruction & HITL Approval** | End-cap display banner claim     | Hinglish $\to$ Photo | Retail display scheme requires photo proof for ₹1,500 reimbursement. Circular is matched, but photo is missing. The agent messages the field rep requesting the display photo. Rep sends photo over WhatsApp. The agent verifies image receipt, updates the dossier to `PENDING_HUMAN_APPROVAL`, and the distributor principal clicks `APPROVE`. |

---

## 6. Implementation Architecture Plan

```
apps/daava/
├── backend/
│   ├── api/
│   │   ├── server.py              # FastAPI application entrypoint
│   │   ├── routes_ingest.py       # File upload endpoints (PDF, CSV, audio)
│   │   ├── routes_webhooks.py     # Kapso webhook receiver & signature check
│   │   ├── routes_claims.py       # Claim dossier review and approval endpoints
│   │   └── routes_simulator.py    # Embedded WhatsApp Web Simulator API
│   ├── engine/
│   │   ├── agent.py               # Autonomous tool-using investigation agent loop
│   │   ├── tools.py               # 10 investigation tool definitions
│   │   ├── rules.py               # Deterministic trade scheme rules engine (R-101 to R-104)
│   │   └── state.py               # Investigation state machine & event log
│   ├── sie/
│   │   ├── client.py              # SIE Client wrapper (Serverless + Fallback)
│   │   ├── perception.py          # Whisper, GLM-OCR, Docling, GLiNER pipelines
│   │   ├── retrieval.py           # BGE-M3 hybrid search + Qwen3 Reranker
│   │   └── guard.py               # Qwen3Guard safety verification
│   └── data/
│       ├── master_catalog.json    # Master FMCG SKU catalog (Britannia, Parle, ITC)
│       └── sample_scenarios/      # 5 synthetic demo test cases (PDF, audio, CSV)
└── frontend/
    ├── app/
    │   ├── page.tsx               # Enterprise distributor dashboard
    │   ├── claims/                # Claim dossier audit view
    │   ├── schemes/               # Active brand scheme circulars
    │   └── simulator/             # Embedded WhatsApp Web Simulator
    └── components/
        ├── ClaimTimeline.tsx      # Evidence trail and step-by-step audit
        ├── ApprovalModal.tsx      # Human-in-the-loop approval gate
        └── WhatsAppChat.tsx       # Interactive chat interface for demo day
```

This concludes the comprehensive pre-build research and dependency audit. All architectural choices, verified model IDs, security protocols, and competitive facts are locked.
