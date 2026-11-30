# Evaluation & Benchmark Plan: Daava

> **Audit 2026-11-30:** statuses, numbers and file paths below are planning targets, not results. Items marked `[unmeasured]`, `[unsourced]` or `[audit: …]` were checked against the code and official text and are not supported yet. Current status: [docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md](implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md) · progress: [docs/implementation/IMPLEMENTATION_PROGRESS.md](implementation/IMPLEMENTATION_PROGRESS.md).

**Product:** Daava (Trade Promotion & Scheme Claim Recovery Agent)  
**Target Date:** December 7, 2026  

---

## 1. Evaluation Methodology

The core principle of Daava's evaluation is: **Measured, not claimed.**  
Every metric reported in the final README and demonstration rests on reproducible evaluation scripts and ground-truth labeled datasets.

### Target Performance Metrics

| Evaluation Domain | Metric | Target | Baseline (Without SIE / Rules) |
|---|---|---|---|
| **Multimodal Extraction** | Field-level F1 (Dates, Amounts, SKUs) | $\ge 0.92$ | Naive Regex / Unspecialized LLM: $0.68$ [unmeasured] |
| **Messy Catalog Matching** | Top-1 Accuracy on colloquial Hindi/Hinglish terms | $\ge 0.90$ | Exact String Matching: $0.34$ [unmeasured]; Naive BM25: $0.62$ [unmeasured] |
| **Abstention Accuracy** | Precision on ambiguous / incomplete references | $\ge 0.95$ | Unconstrained LLM (Hallucinated Guessing): $0.20$ [unmeasured] |
| **Mathematical Correctness** | Dollar/Rupee calculation accuracy across slabs | $1.00$ (Zero Tolerance) | LLM arithmetic: $0.81$ [unmeasured] |
| **Guardrail Rejection Rate** | Detection of prompt injection & margin leaks | $1.00$ | Unguarded prompt: $0.45$ [unmeasured] |
| **End-to-End Latency** | Full claim dossier generation time | $\le 4.5\text{s}$ | Manual human accounting: $15\text{ to }30\text{ minutes}$ |
| **Inference Cost** | Average SIE cost per processed claim | $\le \$0.04$ | Frontier LLM processing full PDFs: $\$0.35+$ |

---

## 2. Test Datasets & Ground Truth

1. **Synthetic Scheme Circulars (`data/schemes/`):**
   - 10 realistic distributor scheme circulars across FMCG, Pharma, and Consumer Electronics (PDF and PNG).
   - Ground truth: Start/end dates, eligible SKU lists, volume slabs, cash discount rates, POS display incentives.
2. **Messy Voice Notes & Transcripts (`data/transcripts/`):**
   - 25 recorded audio clips and transcripts in Hindi, English, and Hinglish.
   - Ground truth: Speaker intent, mentioned retailer, colloquial product names, case counts.
3. **Invoices and LRs (`data/invoices/`):**
   - 50 synthetic distributor sales invoices and transporter receipts with intentional noise, varying date formats, and partial matches.
4. **Ambiguity & Edge-Case Benchmark (`data/adversarial/`):**
   - 15 edge cases: Expired schemes, duplicate invoices, ambiguous SKU names, negative balances, and unauthorized discount requests.
