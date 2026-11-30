# Demonstration Script: Daava

> **Audit 2026-11-30:** statuses, numbers and file paths below are planning targets, not results. Items marked `[unmeasured]`, `[unsourced]` or `[audit: …]` were checked against the code and official text and are not supported yet. Current status: [docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md](implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md) · progress: [docs/implementation/IMPLEMENTATION_PROGRESS.md](implementation/IMPLEMENTATION_PROGRESS.md).

**Event:** Infer-a-Thon 2026 (Judging Round)  
**Track:** Track 1 (Agentic Businesses in India)  
**Format:** 3-Minute Live Interactive Demonstration  

---

## 1. Opening README 4-Line Anchor (0:00 - 0:20)

> **Workflow:** Whose job is this, and how is it done today?  
> *It is an Indian FMCG/Pharma distributor's accountant's job. Today they spend 15–20 days every month manually matching paper brand circulars to invoices, losing 2% of their margin to rejected promotion claims.*  
> 
> **Input:** What comes in, and in what form?  
> *Scanned PDF brand circulars, WhatsApp voice notes from sales reps in Hindi, delivery challan photos, and ERP CSV sales ledgers.*  
> 
> **Action:** What does your agent produce or change?  
> *It transcribes, extracts slabs, matches colloquial SKUs to ERP codes, calculates tier payouts deterministically, and prepares audit-ready claim dossiers.*  
> 
> **Proof:** How do you show it got it right?  
> *Every rupee is traced to an exact invoice number and circular clause; ambiguous references trigger clarification rather than guesses; money-committing actions wait for human approval.*  

---

## 2. Live Scenario Walkthrough (0:20 - 2:40)

### Case 1: Normal Ingestion & Happy Path (0:20 - 0:50)
- **Input:** Upload "Britannia Monsoon Slabs Circular" PDF and a matching sales invoice PDF.
- **Agent Action:** 
  - `PaddleOCR-VL` extracts circular text.
  - `GLiNER` pulls out slab tiers ($50\text{ cases} \to \text{₹}20/\text{case}$).
  - Rules engine confirms 60 cases sold within window.
  - Generates claim for ₹1,200 with full invoice citation.

### Case 2: Multimodal Voice Note Resolution (0:50 - 1:25)
- **Input:** Play a 12-second Hindi voice note: *"Gupta store ko 30 peti Bourbon aur 20 peti Marie diya hai."*
- **Agent Action:**
  - Whisper transcribes to Hindi/Hinglish.
  - Hybrid search + BGE reranker resolves "Bourbon" $\to$ `SKU-BRIT-BRB-120G` (confidence 0.89).
  - Pydantic record constructed with zero retyping.

### Case 3: Ambiguous Reference & Abstention (1:25 - 1:55)
- **Input:** WhatsApp text: *"Bhaiya 20 peti biscuit ka claim daal do."*
- **Agent Action:**
  - Evaluates catalog: Finds Marie Gold, Bourbon, and Good Day all matching with equal low confidence.
  - Abstains from guessing.
  - Generates WhatsApp query in Hindi: *"Aapne kaunse biscuit ka claim bola hai? Marie ya Bourbon?"*

### Case 4: Rule-Based Hold / Rejection (1:55 - 2:20)
- **Input:** Invoice dated November 28 for a scheme ending November 15.
- **Agent Action:**
  - Evaluates Rule R-101 (Eligibility Window).
  - Rejects claim automatically; displays clear citation: *"Rule R-101 Violated: Invoice date 28-Nov-2026 is after scheme cutoff 15-Nov-2026."*

### Case 5: Human-in-the-Loop Approval (2:20 - 2:45)
- **Input:** Quarterly volume achievement claim for ₹45,000.
- **Agent Action:**
  - Status sets to `PENDING_HUMAN_APPROVAL`.
  - Reviewer inspects mathematical breakdown on dashboard.
  - Principal clicks `APPROVE`. State commits, and verified JSON dossier is exported.

---

## 3. Technical Wrap-up & SIE Evidence (2:45 - 3:00)
- Highlight the telemetry console: show actual SIE latency (`ttft_ms`, `queue_ms`), cost breakdown ($0.03 per claim [unmeasured; local zero-spend build costs $0 in API fees]), and guard model audit logs.
