# Candidate Architectures (top 5 + Sauda)

Every architecture uses the same three layers:
- **Planner**: a frontier LLM with tools. Claude is assumed; whether it is allowed in Track 1 is unknown (requirements E2).
- **SIE perception and ranking**: Serverless models only, `remote="forbid"` on sensitive inputs.
- **Deterministic core**: Python that computes, verifies and gates actions.

Model IDs are checked against the 2026-11-17 catalogue (superlinked/01 §2). "Why this model" is a hypothesis that the ablation in 04 tests.

---
## N1 Milaan: two-party ledger reconciliation (Track 1)
**Job:** before year-end, or when a buyer's balance disagrees, reconcile *our* ledger with the *counterparty's* ledger statement. Explain every difference with evidence, then send a balance-confirmation with an adjustment schedule.

```mermaid
flowchart LR
  A[Our ledger CSV / Tally export] --> N[Normalizer: dates, amounts, voucher types]
  B[Counterparty statement: PDF / photo / Excel] --> OCR[LightOnOCR-3-4B / GLM-OCR] --> TAB[gliner2-large-v1 schema: row fields] --> N
  C[Chats / emails / debit notes / TDS certificates] --> PII[pii-redact] --> DEC[GLiNER2.5-Decide: credit-note? rate-diff? TDS? short-supply? payment-claim?] --> F[gliner2: amount, date, ref]
  N --> M[Deterministic matcher: exact ref, amount±tolerance, date window, many-to-one]
  M -- unmatched rows --> AG[Claude agent: hypothesize cause]
  AG -- tool: find_evidence --> E[bge-m3 dense+sparse → Qwen3-Reranker-4B over chats/docs]
  AG -- tool: propose_adjustment --> V[Verifier: recompute both closing balances; must converge or stay listed]
  V --> OUT[Reconciliation statement + balance confirmation draft]
  OUT --> G[Qwen3Guard on outgoing text] --> H{Owner approves}
  H --> K[Kapso: send to counterparty / receive their statement]
```
- **Why an agent:** unmatched rows need hypotheses ("their ₹12,400 lower = TDS 2% on ₹6.2 lakh? or credit note CN-118 they haven't booked?"). Each hypothesis is tested with evidence retrieval and arithmetic, then accepted, rejected or asked about.
- **Verification:** the arithmetic invariant. Opening balance plus explained adjustments must equal the counterparty's closing balance; any unexplained residual is shown, never hidden.
- **SIE models (5):** OCR, gliner2 schema, Decide, bge-m3 + Qwen3-Reranker-4B, pii-redact. Optional: Hy-MT2 for Hindi notes, Qwen3Guard.

## E6 PII Leak Plumber (Track 2)
**Job:** find where an application leaks personal data into logs, traces or analytics events, fix it at the source, and prove the fix.

```mermaid
flowchart LR
  R[Repo + test suite] --> RUN[Run tests/app scenarios with synthetic Indian PII fixtures] --> T[Captured logs, traces, events]
  T --> DET[pii-redact + gliner_multi_pii + regex/checksum: Aadhaar Verhoeff, PAN, UPI, +91]
  DET --> CL[GLiNER2.5-Decide: real leak vs hashed/masked vs test noise]
  CL --> LOC[Locate source: structured logger caller info → else bge-m3/Qwen3-Embedding + Qwen3-Reranker over code chunks]
  LOC --> AG[Claude agent: choose fix: mask helper / drop field / hash / allow-list]
  AG --> PATCH[Patch + unit test asserting masking]
  PATCH --> VER[Re-run same scenarios → re-scan; tests green; leak count 0 for fixed sinks]
  VER --> PR[PR with before/after leak table]
```
- **Why an agent:** the fix choice depends on context (is the field needed? is it already hashed?), and locating the emitting line can take several steps.
- **Verification:** deterministic. The same scenario is re-run, the same detector re-scans, and the leak counts are compared; tests must pass.
- **SIE models (4–5):** pii-redact (core), gliner_multi_pii (multilingual names), Decide, embedding + reranker for code location, Qwen3Guard optional on PR text.

## E2 Flake Fixer with proof (Track 2)
```mermaid
flowchart LR
  F[Flaky test id + history] --> REP[Reproduce: rerun N× with shuffle/seed/parallelism/time skew]
  REP --> LOGS[Pass/fail logs] --> EX[gliner2/NuNER: error types, resources, timing]
  EX --> DEC[GLiNER2.5-Decide: order-dependence / shared state / time / async wait / network / resource leak]
  DEC --> RET[Qwen3-Embedding + Qwen3-Reranker: similar past fixes, relevant fixtures/helpers]
  RET --> AG[Claude: hypothesis → targeted experiment, e.g. run in isolation, freeze time]
  AG --> FIX[Patch] --> PROVE[Run 200× under stress matrix; compare failure rate vs baseline with a binomial test]
```
- **Verification:** a statistical proof. For example, 0/200 failures after the fix vs k/200 before, with a stated confidence.

## E9 Retrieval Model Migration (Track 2; SIE-native)
```mermaid
flowchart LR
  Q[Production query log + corpus] --> SAMP[Stratified sample] --> GEN[Qwen3.8-27B: synthetic queries for uncovered docs]
  SAMP --> LAB[Judge set: Qwen3-Reranker-4B scores + Claude adjudication on disagreements]
  LAB --> EVAL[Run old vs candidate encoders: bge-m3, Qwen3-Embedding-4B, arctic-l-v2, sparse, hybrid]
  EVAL --> AG[Claude: pick, check segments e.g. Hindi queries, IDs, long docs]
  AG --> PLAN[Reindex plan + dual-read shadow + rollback threshold]
  PLAN --> VER[Shadow: recall@k and latency on held-out set; cost per 1M docs]
```
- **Verification:** a held-out judgement set, with the confidence interval on the nDCG difference reported.

## E10 Recipe/README Drift Sentinel (Track 2; ecosystem)
```mermaid
flowchart LR
  RP[Repo of runnable examples e.g. SIE cookbook] --> RUN[Run each recipe live in sandbox] --> OUT[Outputs]
  RD[README claims: tables of expected outputs] --> CLM[gliner2 schema: claimed values]
  OUT & CLM --> CMP[Deterministic compare for numbers/labels; Qwen3-Reranker/bge-m3 similarity for prose]
  CMP --> DEC[GLiNER2.5-Decide: model drift / code bug / env issue / README stale]
  DEC --> AG[Claude: propose README update or code fix; re-run to verify]
  AG --> ISS[Issue/PR following CONTRIBUTING.md]
```

## H1 Sauda (Hisaab reframed): trade-agreement reconstruction
Same perception stack as N1, plus `openai/whisper-large-v3-turbo` for voice notes. Output: a dated "agreement record" per relationship (rate, discount, credit days, returns policy, freight terms), each field linked to source evidence, and a contradiction list. It depends most on Hinglish ASR (X1), which is why it ranks below N1.

## Cross-candidate infrastructure (reusable across all, buildable before Dec 5 because it is generic)
- SIE wrapper that logs model, latency, `served_by`, retries and estimated cost.
- Evidence store (SQLite) with source anchors: file, line, char span, page/bbox, audio timestamp.
- Agent tool schema validation and an action-approval gate.
- Metrics page: per-stage accuracy on a gold set, abstain rate, cost per task.
