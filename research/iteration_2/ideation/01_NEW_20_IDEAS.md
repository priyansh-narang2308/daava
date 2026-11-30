# 20 New Ideas (10 per track)

These are new and not renamed from iteration 1's 32-idea portfolio (`ideation/01`). Where an idea is near an old one, the difference is stated.

Field key: **Prob** problem · **User** · **Fail** why existing products fail · **Insight** · **Agentic** · **SIE** · **Infra** · **MVP** · **Demo** · **Metrics** · **Comp** competitors · **Cook** cookbook overlap · **Risk** · **7d** seven-day feasibility.

Unless a URL is given, competitor statements are hypotheses to verify. Market sizes are not estimated here: nothing in this file is a measured statistic.

---
# Track 1 — Agentic Businesses in India

### N1 Milaan: two-party ledger reconciliation and balance confirmation
- **Prob:** Our ledger says the buyer owes ₹4.12 lakh; their ledger says ₹3.71 lakh. The ₹41k gap is TDS not booked, a credit note they never received, a rate difference, a short supply, or a payment in transit. Until it is explained, collections stall and year-end confirmations can't be signed.
- **User:** Accounts person at a B2B SME; CA firm doing year-end confirmations for clients.
- **Fail:** Collections tools (Tagaada) chase and collect confirmations. Bank-matching tools match bank credits. Neither, from its own pages, *explains a counterparty difference* using chats and documents.
- **Insight:** Every difference has a small set of causes, each testable with arithmetic plus a piece of evidence. That makes this a hypothesis-testing loop with a hard success criterion: the balances converge.
- **Agentic:** Match → list residuals → hypothesize cause → retrieve evidence → test arithmetically → accept, ask or reject → request missing documents from the counterparty (Kapso) → re-plan when new documents arrive.
- **SIE:** OCR of counterparty statements (LightOnOCR-3/GLM-OCR) · gliner2 row/field schema · Decide (difference type) · bge-m3 + Qwen3-Reranker-4B (evidence) · pii-redact.
- **Infra:** Python matcher, SQLite evidence store, Claude tools, small web UI, Kapso webhook (optional).
- **MVP:** 3 counterparties, 2 ledgers each, ~12 seeded differences of 6 types; chats + debit notes + a TDS certificate; reconciliation statement + confirmation draft.
- **Demo:** Counterparty sends a photo of their ledger over WhatsApp → the agent explains ₹41,200 as ₹12,400 TDS + ₹18,000 CN-118 unbooked + ₹10,800 rate difference (evidence: voice-note transcript or chat line) → residual ₹0 → sends the adjustment schedule.
- **Metrics:** % residual amount explained; correct-cause accuracy; false adjustments (target 0); time vs manual (team-timed).
- **Comp:** Tagaada CA view; AI Accountant (https://www.aiaccountant.com/products/vendor-bill-matching); Tally.
- **Cook:** check_invoice_against_claim / map_financial_statements (mechanics only). Low problem overlap.
- **Risk:** Problem frequency unvalidated; Tally users may already have workflows; counterparty statements vary widely.
- **7d:** Good. Core is deterministic plus moderate perception.

### N2 Scheme-claim recovery for distributors
- **Prob:** FMCG/pharma distributors run brand schemes (slab discounts, display, free goods) announced in circulars, often images or PDFs, sometimes in Hindi. They claim reimbursement, and claims get delayed or deducted. Disputes are public (Honasa vs AICPDF on pending claims: https://cwv.yourstory.com/2024/11/honasa-clarifies-quantum-unsold-inventory-distributors-body).
- **User:** Distributor accountant / owner.
- **Fail:** Claim software is mostly brand-side (TPM). The distributor's own records sit in Tally plus WhatsApp images.
- **Insight:** A scheme circular is a *program* (eligibility rules + payout formula). Extract it once, then compute every eligible claim from sales data, deterministically.
- **Agentic:** Parse circulars → build rule objects → ask when ambiguous → compute claims → assemble the claim pack → reconcile brand credit notes against claims → flag short-settled claims with reasons.
- **SIE:** OCR (circular images) · gliner2 schema for scheme terms · Decide (scheme type) · Hy-MT2 (Hindi circulars) · bge-m3 to link credit notes to claims.
- **MVP:** 5 synthetic circulars, 3 months of sales, 2 brand credit-note statements.
- **Demo:** "Brand paid ₹62k against ₹95k claimed. The agent finds ₹21k missed because the slab was met in week 4 after a return was reversed, and ₹12k deducted without reason. Claim pack generated."
- **Metrics:** Claim amount accuracy vs gold; missed-claim recall.
- **Comp:** DMS / TPM vendors (verify). **Cook:** none close.
- **Risk:** Circular formats are proprietary; we have no real samples; claim rules vary by brand.
- **7d:** Medium (rule extraction is the hard part).

### N3 GST notice responder
- **Prob:** SMEs receive discrepancy notices (e.g., return mismatches). Replies need reconciling returns with books and invoices.
- **User:** Small CA firm / SME accountant.
- **Fail:** Compliance suites file returns. Notice replies remain manual (hypothesis).
- **Insight:** A notice lists numeric discrepancies, and each can be decomposed and explained like N1.
- **Agentic:** Read notice → extract discrepancy table → reconcile → draft reply with annexures → mark items needing tax judgement.
- **SIE:** OCR, gliner2 schema, Decide, bge-m3 retrieval of invoices.
- **MVP / Demo:** One synthetic notice, books, returns → reply draft with annexure.
- **Metrics:** Discrepancy explained %.
- **Comp:** Tax tech firms (verify). **Cook:** low.
- **Risk:** Legal advice liability; needs tax expertise to judge drafts; notice formats.
- **7d:** Medium.

### N4 Landed-cost quote normalizer (procurement)
- **Prob:** Quotes arrive as WhatsApp text, PDFs and photos with different units, GST inclusion, freight, credit days and MOQ, so comparing them is error-prone.
- **User:** Purchase manager at an SME manufacturer.
- **Fail:** ERPs need structured quotes. Nobody normalizes the messy ones (hypothesis).
- **Insight:** Comparison needs *landed cost per usable unit*, including credit-days value. That is pure math once the terms are extracted.
- **Agentic:** Extract terms → ask suppliers for missing terms (Kapso) → normalize → rank → draft counter-offers citing the best competing terms.
- **SIE:** OCR, gliner2 schema, Decide (term type), Qwen3.8 drafts.
- **Demo:** 4 quotes → "Supplier B is cheapest at ₹212/kg landed despite the higher list price".
- **Metrics:** Normalization accuracy.
- **Comp:** Procurement SaaS (verify). **Cook:** low.
- **Risk:** Feels like a calculator; agentic depth is modest.
- **7d:** Good.

### N5 RA-bill measurement dispute agent (construction subcontractors)
- **Prob:** Subcontractors' running-account bills are cut by site engineers. Evidence lives in measurement books, site photos and WhatsApp.
- **User:** Small civil subcontractor.
- **Agentic:** Line-by-line comparison of claimed vs certified quantities, evidence retrieval (photos, measurements), dispute letter.
- **SIE:** OCR, SAM3/grounding-dino on site photos (weak link), gliner2, rerank.
- **Risk:** Photo evidence rarely proves quantity; domain-heavy; no data. **7d:** Low-medium.

### N6 TPA query responder for small hospitals
- **Prob:** Cashless claims get queries from TPAs; billing staff assemble answers from case files.
- **Agentic:** Parse query → find documents → draft response → flag missing documents.
- **SIE:** OCR, gliner2, rerank over case file, pii-redact (essential).
- **Comp/Cook:** Cookbook healthcare/insurance recipes overlap mechanically (check_invoice_against_claim, add_outside_notes_to_chart).
- **Risk:** Health data sensitivity; needs medical judgement. **7d:** Medium.

### N7 GeM/tender eligibility and document-gap agent
- **Prob:** MSMEs miss tenders on eligibility or document gaps.
- **Agentic:** Parse bid document → eligibility matrix vs company profile → gap list → chase documents.
- **SIE:** docling/OCR, gliner2, Decide, rerank.
- **Cook:** check_kyc_documents_against_policy (mechanics, high). **Risk:** looks like a checklist checker. **7d:** Good.

### N8 Expiry / breakage return settlement (pharma distribution)
- **Prob:** Chemists return expired stock, distributors claim credit from manufacturers, and the credit notes lag or are short.
- **Agentic:** Batch/expiry extraction from photos of strips, eligibility per manufacturer policy, claim pack, credit-note reconciliation.
- **SIE:** OCR on strip photos (hard), gliner2, Decide, rerank.
- **Risk:** OCR on blister packs; no data. **7d:** Medium-low.

### N9 Credit-hold release advisor
- **Prob:** Orders from buyers over their credit limit wait for the owner's judgement.
- **Agentic:** Assemble evidence (promises kept, recent payments, disputes, seasonality) → recommend release/hold with conditions.
- **Comp:** OrderDak already holds orders for credit limit with release reasons (https://orderdak.com). **Risk:** overlap. **7d:** Good.

### N10 POSP commission reconciliation (insurance agents)
- **Prob (hypothesis):** Point-of-sale insurance agents receive commission statements from several insurers in different formats, and mismatches against policies sold go unchallenged.
- **Agentic:** Parse statements → match policies → compute expected commission → dispute list.
- **SIE:** OCR, gliner2, bge-m3 matching.
- **Risk:** Pain unverified; same pattern as N1 but a weaker problem. **7d:** Good.

---
# Track 2 — Agentic Engineering

### E1 Bisect Hunter
- **Prob:** "It got slower / it broke sometime last week": finding the culprit commit is slow when builds are slow.
- **Agentic:** Write a reproducer (test or benchmark) → validate it fails on HEAD and passes on the base → order bisection by suspicion (rerank commits vs symptom) → run → verify by reverting the culprit.
- **SIE:** Qwen3-Embedding + Qwen3-Reranker (commit suspicion), gliner2 (extract symbols from the report). SIE use is modest.
- **Metrics:** Builds needed vs plain `git bisect`; culprit correctness.
- **Comp:** git bisect run, Sentry suspect commits. **Risk:** smart ordering may not beat binary search by much. **7d:** Good.

### E2 Flake Fixer with statistical proof
- **Prob:** Flaky tests erode CI trust. Tools quarantine them and few fix them with proof.
- **Agentic:** Reproduce under a stress matrix → classify root cause → targeted experiments → patch → prove with N reruns (binomial test).
- **SIE:** gliner2/NuNER extraction, Decide classification, embed + rerank past fixes.
- **Comp:** Trunk, BuildPulse claim fix/eliminate (competitors/02). **Risk:** demo time (200 reruns must be fast; use a small suite). **7d:** Medium.

### E3 Safe Migration Rewriter (SQL)
- **Prob:** Schema migrations lock tables or break deploys.
- **Agentic:** Apply to a shadow DB with seeded volume → detect long locks/rewrites → rewrite as expand/contract steps → verify on the shadow.
- **SIE:** Limited (rerank of migration docs/runbooks). **Comp:** Squawk, Atlas lint (verify). **Risk:** SIE adds little. **7d:** Medium.

### E4 Repro First: issue → failing test
- **Prob:** Bug reports (sometimes screenshots, sometimes non-English) don't come with reproducers.
- **Agentic:** OCR screenshot → extract error/steps → locate code → write a failing test → confirm it fails for the right reason → hand off to fix.
- **SIE:** OCR, gliner2, Hy-MT2, embed + rerank code. **Comp:** coding agents generally. **7d:** Medium.

### E5 Canary Verdict
- **Prob:** Post-deploy verification is eyeballing dashboards.
- **Agentic:** Diff log templates and traces between baseline and canary → classify new error patterns → decide promote/rollback → open a ticket with evidence.
- **SIE:** Embeddings for log template clustering, Decide, rerank.
- **Cook:** flag_unusual_logs_and_investigate (high). **Risk:** cookbook overlap. **7d:** Medium.

### E6 PII Leak Plumber
- **Prob:** Apps leak personal data into logs, traces and analytics. In India this includes Aadhaar, PAN, UPI IDs and phone numbers. Data-protection obligations (DPDP Act 2023; the rules' timeline must be verified from a primary source) raise the stakes.
- **User:** Backend team / security engineer at a fintech, healthtech or e-commerce company.
- **Fail:** Static scanners flag patterns in code; log DLP masks downstream. Neither fixes the source and proves it (to verify per vendor).
- **Insight:** Run the app with synthetic PII fixtures and watch what comes out. Every leak is then observed, not guessed, and the re-run is the proof.
- **Agentic:** Instrument → run scenarios → detect → triage (real/masked/test) → locate the emitting code → choose a fix → patch + test → re-run → PR.
- **SIE:** pii-redact (core), gliner_multi_pii, Decide, embedding + reranker for code location, Qwen3Guard optional.
- **MVP:** A small FastAPI/Express demo app with 8 seeded leaks (log line, exception message, analytics event, trace attribute, URL query string, debug dump, third-party SDK payload, error-report breadcrumb).
- **Demo:** "Before: 23 PII occurrences across 8 sinks. Agent opens one PR. After: 0 in 7 sinks, 1 flagged as needing a human decision (vendor SDK). Tests green."
- **Metrics:** Leak recall/precision vs seeded gold; fix success; tests passing; false-masking count.
- **Cook:** Mechanics overlap with security recipes (check). Problem overlap low.
- **Risk:** Seeded leaks feel staged → add one real OSS app run; detector recall on Indian identifiers (X8).
- **7d:** Good.

### E7 Stale feature-flag remover with proof
- **Agentic:** Find fully-rolled-out flags → remove dead branches → run tests → PR. **SIE:** little. **Comp:** Uber Piranha (OSS). **7d:** Good, but low SIE fit.

### E8 Test Impact Selector
- **Agentic:** Rank tests for a diff (rerank tests vs diff + coverage), run the top-k, then verify recall nightly against the full run. **SIE:** embed + rerank (core). **Comp:** Launchable and others (verify). **Risk:** less "agentic". **7d:** Good.

### E9 Retrieval Model Migration agent
- **Prob:** Teams pick an embedding/reranker once and never revisit it. Switching is risky: you need a judgement set, a comparison, a reindex and a rollback plan.
- **User:** Search/RAG engineer.
- **Fail:** Eval tools measure. Nobody executes the migration decision end-to-end on your data (hypothesis).
- **Insight:** SIE makes candidate models one identifier swap apart ("Swap an OCR model with one identifier change" is a docs page), so the expensive part is the *evaluation and decision*. That part is agent work.
- **Agentic:** Sample queries → synthesize missing queries → label with a cheap reranker + frontier adjudication → evaluate candidates by segment → choose → plan reindex → shadow-verify.
- **SIE:** encode (several models), score (Qwen3-Reranker-4B), generate (Qwen3.8 queries). Core to the product.
- **Demo:** "Your hybrid search on bge-m3: the agent finds Qwen3-Embedding-4B better on Hindi queries by X (measured), worse on part numbers, and recommends hybrid with sparse. Plan + shadow results."
- **Metrics:** Agreement of the cheap labeller with human labels; decision stability.
- **Risk:** Less visceral for non-search judges. **7d:** Good.

### E10 Recipe / README Drift Sentinel
- **Prob:** Example repos and docs rot. Model outputs drift away from what READMEs claim, and the SIE cookbook asks contributors to "report the difference" (AGENTS.md).
- **Agentic:** Run examples → extract claimed outputs from READMEs → compare → classify drift → propose a README or code fix → re-run → issue/PR.
- **SIE:** gliner2 (claims), Decide (drift class), embed/rerank (prose similarity).
- **Demo:** Run 5 cookbook recipes live; show detected drift (if any, honestly) and a drafted PR.
- **Risk:** Might find nothing to fix. Narrow audience. Running recipes costs credits. **7d:** Good.
