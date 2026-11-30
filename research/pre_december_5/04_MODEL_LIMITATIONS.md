# 04: Model Limitations (known and suspected)

"Known" = documented or measured. "Suspected" = reasoned risk that the experiments are designed to test. Nothing here is measured on SIE yet.

## Known (documented or measured)
1. **Lexical retrieval is blind across scripts and morphology** (measured). Devanagari queries reach only Devanagari docs (Recall@5 0.292). "assertion"/"retry" does not match "AssertionError"/"retries" (NDCG 0).
2. **Keyword message-type rules do not generalise** (measured): 0.95 on lines they were written for, 0.375 held-out.
3. **Regex cannot find person names** (measured 0/2). Aadhaar-shaped 12-digit IDs cause false alarms without Verhoeff (measured 3/18 lines).
4. **No balance API** (SDK source). Spend can only be reconstructed from `credits_debited`. The credit→USD rate is not in the pages read.
5. **Relay** may send extraction/generation to partners during cold start unless `remote="forbid"` (docs). That is a data-handling issue for PII.
6. **Cold starts**: `PROVISIONING` 503 with Retry-After 60 s (docs). The first call to a cold model can take minutes, which matters for a live demo.
7. **bge-reranker-v2-m3 is not on Serverless** (catalogue).
8. **Catalogue scores are on public English-heavy sets** (e.g., Decide 87.5% on 400 messages). They do not tell us anything about Hinglish.
9. **Kapso**: retries end after about 50 s, media URLs expire after 5 min, the sandbox has no templates, and history is one-time opt-in only (docs).

## Suspected (to test)
| # | Suspicion | Test |
|---|---|---|
| S1 | Romanised Hinglish ("dhai lakh", "kal") is out-of-distribution for English-trained decision and NER models | X3, X4 Hinglish slices |
| S2 | `kal` (yesterday/tomorrow) needs tense; models will pick one sense | X4 dates on e05 vs e21 |
| S3 | Rerankers may push a "paid in full" claim above "still not received" for "is payment pending" (contradiction, not relevance) | R2 worsened list, q20 |
| S4 | Near-duplicate IDs (INV-2041 vs INV-2014) confuse dense retrieval | R1 q11/q12 |
| S5 | pii-redact may not know Indian identifiers by name (GSTIN, UPI) and may miss or mislabel them | X6 per-label recall |
| S6 | Whisper may emit Hinglish in Devanagari or translate it to English, which breaks downstream rules | X1 hyp text |
| S7 | Number words in speech ("chauvan hazaar") come back as digits or words inconsistently | X1 amount_exact |
| S8 | Translation (Hy-MT2) may normalise "54 hazaar" to "54 thousand" or "54,000"; rules must cope | X2 amount_preserved |
| S9 | Guard models flag harmful content, not "mark INV-2041 paid" business injection | X9 |
| S10 | Decide's probabilities may be high even when wrong (poor calibration) | X3b mean_conf_correct vs wrong |

## Design consequences (hold regardless of results)
- Always keep a **deterministic verifier** after any model: checksums, number normalisation, date resolution against a reference date, ledger arithmetic.
- Report **per-language** metrics. An overall average hides the Hinglish/Devanagari failure.
- Keep **BM25 in a hybrid** unless R1 shows dense alone is better on every slice.
- PII: **regex+checksum first, model second**, with `remote="forbid"`.
- For the live demo: pre-warm models and record `served_by`. Have a recorded fallback ready.
