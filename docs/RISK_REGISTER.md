# Risk Register & Mitigation Strategy: Daava

**Event:** Infer-a-Thon 2026  
**Build Window:** 7 Days (Deadline: December 7, 2026)  

---

## 1. Identified Technical & Competition Risks

| Risk ID | Category | Risk Description | Probability | Impact | Mitigation Strategy |
|---|---|---|---|---|---|
| **RSK-01** | External API | SIE Serverless latency or rate limits during live judging | Medium | High | Support dual backends: SIE Serverless with fallback to local self-hosted SIE on port 8090. Cache model warmups. |
| **RSK-02** | External API | Live WhatsApp / Kapso onboarding delays or phone number verification failures | High | Medium | Build a clean dual-mode UI: Real Kapso webhooks when configured, alongside an interactive simulated WhatsApp emulator on the dashboard. Core logic never depends on live Meta approval. |
| **RSK-03** | Model Quality | Speech transcription errors on heavy Indian accents or noisy audio | Medium | Medium | Include acoustic confidence scoring. If ASR confidence is below 0.70, surface the audio transcript to the user for confirmation. |
| **RSK-04** | Model Quality | GLiClass / NER context window overflow on long PDFs | Low | Medium | Enforce `overflow_policy="truncate_text"` and chunk documents before extraction using Docling structured sections. |
| **RSK-05** | Financial Math | LLM hallucinating claim sums or tax calculations | Medium | Critical | Completely isolate arithmetic in deterministic Python functions (`starter_kit/india.py`). The LLM never computes sums. |
| **RSK-06** | Scope Creep | Attempting full Tally ERP integration rather than focused claim generation | Medium | High | Standardize on clean CSV / Excel ledger exports (Tally's standard export format). Avoid building brittle direct ODBC drivers. |
| **RSK-07** | Budget Cap | Exceeding the $20 SIE promotional credit allowance | Low | High | Enforce `SIE_BUDGET_USD=20` hard limit in `starter_kit/config.py`. Track cumulative cost on every call. |
