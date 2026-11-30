# 09: Track Decision Framework and Capability Modules

No track is chosen. This file describes **reusable capability modules** for each track, plus the questions that decide the track once the briefs are out.

## A. Track choice: decide from the briefs, not now
| Question (answer from official text + measured evidence) | Favours |
|---|---|
| Do the Track 1 briefs require voice/Hinglish understanding at their core? If yes, did X1 and X3 PASS? | T1 if passed; otherwise T1 only with a text/document core |
| Do the Track 2 briefs reward a measurable before/after (tests pass, leaks to zero, latency down)? | T2: verification is easy and cheap |
| Is a frontier LLM allowed in Track 1? (unknown today) | If not, T1 planner runs on SIE generate models (X10 untested) |
| Which track's data can we credibly synthesise in 2 days? | Whichever has more |
| Team skills: Hindi speaker? backend/security engineer? | T1 needs the former; T2 benefits from the latter |
| How many SIE jobs are real, not bolted on, in the best shape per track? | More real jobs → stronger SIE story |
| Is one team allowed to enter both tracks? (unknown) | If yes, do not split a small team anyway: one strong entry |

Scoring uses `08` Step 5 with official weights only.

## B. Capability modules
Each module is a small, testable unit that can be reused across many problem statements. Evidence: E/D/U as in `03`.

### Track 1: Agentic Businesses in India
| Module | Job | SIE model(s) | Deterministic partner (measured) | Evidence | Typical brief signals |
|---|---|---|---|---|---|
| T1-M1 Message understanding | Classify a WhatsApp or SMS line: order, promise to pay, dispute, price talk, payment claim, other | Decide / DeBERTa | Keyword rules: held-out 0.375 (weak) | U (X3) | follow-ups, collections, order taking |
| T1-M2 Field extraction | Amounts (hazaar/lakh), dates (kal/parson), invoice refs, quantities, parties | gliner2 | Normaliser: held-out F1 0.75–1.0 | E (rules) / U (model) | invoices, credit terms, disputes |
| T1-M3 Voice notes | Hinglish ASR → T1-M1/M2 | Whisper turbo; Kapso transcript | — | U (X1) | phone-based follow-ups |
| T1-M4 Documents | Statement/invoice photo → fields | GLM-OCR / LightOnOCR → gliner2 | Checksums, totals arithmetic | U (X7 only synthetic) | multilingual documents |
| T1-M5 Cross-lingual memory | Find related past messages/documents across Devanagari, Hinglish, English | bge-m3 / Qwen3-Emb + reranker | BM25 (NDCG@5 0.716; Devanagari recall 0.29) | U (R1/R2) | relationship-driven deals, history |
| T1-M6 Ledger reasoning | Match claims to invoices/payments; explain differences | (LLM planner) | Exact arithmetic, TDS/GST rules | — (no model needed) | reconciliation, credit |
| T1-M7 Channel | WhatsApp in/out | Kapso | HMAC/idempotency harness (E, mock) | E (mock) | WhatsApp workflows |
| T1-M8 Safety | Injection in customer chat; PII in messages | Qwen3Guard; pii-redact | Regex+checksum PII (F1 0.959) | E (regex) / U (models) | trust, compliance |

### Track 2: Agentic Engineering
| Module | Job | SIE model(s) | Deterministic partner | Evidence | Typical brief signals |
|---|---|---|---|---|---|
| T2-M1 Code/log retrieval | Find relevant files, tests, past incidents for a failure | bge-m3 / Qwen3-Emb + reranker | BM25 (fails on "assertion" vs "AssertionError") | U (R1) | debugging, SRE, migrations |
| T2-M2 Log/trace classification | Failure type (timeout, assertion, flaky, infra) | Decide | Regex on error classes | U | CI, testing, SRE |
| T2-M3 Technical entity extraction | Test names, libraries, versions, files, tables | gliner2 | Regex for versions/paths | U (X4 tech slice) | migrations, dependency upgrades |
| T2-M4 Sensitive-data detection | PII and secrets in logs, traces, diffs | pii-redact; gliner_multi_pii | Regex+checksum + key/token patterns (E) | E (regex) / U (models) | security, compliance |
| T2-M5 Verification loop | Re-run tests or scans; prove before/after | — | Test runner, statistics for flakiness | — | any "fix" brief |
| T2-M6 Retrieval evaluation | Measure a search system and compare models/configs | Embeddings + rerankers | Metric code (E: Recall@5, MRR, NDCG@5 in `baselines.py`) | E (metrics) | RAG, search quality, model migration |
| T2-M7 Guardrail on agent actions | Block unsafe tool calls / prompt injection from repo content | Qwen3Guard | Allow-lists | U (X9) | autonomous coding agents |

### Shared infrastructure (reusable in either track)
- SIE client wrapper with budget, `credits_debited` accounting, `served_by` logging, `remote="forbid"` option (pattern: `experiments/sie_validation.py`).
- Metric library: retrieval metrics, P/R/F1, WER/CER, per-language slices (`baselines.py`).
- Synthetic Indian data generators with checksums (`lib/indian_ids.py`, `gen_pii_data.py`).
- Mock-webhook harness (`kapso_mock/`).

## C. What the modules do not decide
They do not pick a product. A brief may need none of them. In that case run `08` Step 3 from scratch and use only the shared infrastructure.
