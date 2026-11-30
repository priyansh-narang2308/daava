# 02: SIE Experiment Results

Last updated 2026-11-19. **No SIE model has been called yet.** Every SIE experiment is BLOCKED because no `SIE_API_KEY` is configured and the promotional balance, card status and auto top-up cannot be checked from code. Per the Phase 3 rule ("If the account or billing configuration cannot be verified, stop and ask for assistance"), paid calls wait for the user.

All numbers below come from scripts in `experiments/` run on 2026-11-19 on small fictional datasets. They are **not** general benchmarks.

## Run ledger
| Run | Kind | Calls | Credits debited | Catalogue est. | Statuses |
|---|---|---|---|---|---|
| `run_summary_20261119-125940` | dry run (no network) | 353 planned | 0 | $0.033 | all NOT_RUN |
| `run_summary_20261119-125934` | live, no key | 0 | 0 | $0 | all BLOCKED ("SIE_API_KEY not set; no call made") |
**SIE credit consumed so far: 0.**

## SIE experiments
| ID | Status | Reason |
|---|---|---|
| PRE, R1, R2, X3, X4, X6, X2, X7, X9 | **BLOCKED** | No key; billing not verified |
| X1, X1b | **NOT RUN** | No consenting real recordings yet, and no key |
| X1S | **BLOCKED** | 6 synthetic TTS clips ready; no key |
| X10 | **NOT RUN** | Opt-in only |

## Deterministic baselines (executed, $0)
### Retrieval (`results/baseline_retrieval.json`, 36 docs / 22 queries)
| Method | NDCG@5 | Recall@5 | MRR | Devanagari Recall@5 (n=2) | Hinglish Recall@5 (n=4) | ms/query |
|---|---|---|---|---|---|---|
| Exact token overlap | 0.702 | 0.655 | 0.911 | 0.292 | 0.792 | 0.02 |
| BM25 (k1 1.5, b 0.75) | 0.716 | 0.678 | 0.926 | 0.292 | 0.792 | 0.03 |
Where lexical methods fail (BM25 NDCG@5 < 0.5):
- **"retry count assertion failure" scores 0.** It shares no exact token with "AssertionError … expected 3 retries".
- **Devanagari queries** ("टूटे कार्टन का क्रेडिट नोट", "गुरुवार तक आटे का ऑर्डर") only reach Devanagari documents. Only 3 docs score above zero, and the matching English and Hinglish documents are missed.
- "damaged cartons credit note for Sharma" ranks the original invoice and an unrelated cancelled order above the Hinglish/Hindi complaints.
These are the cases R1 must fix for embeddings to earn their place.

### Extraction (`results/baseline_extraction.json`, reference date 2026-11-10)
| Field | Dev F1 (40 lines; rules written on these) | **Held-out F1 (16 lines; scored once)** |
|---|---|---|
| Amounts (₹, hazaar/lakh/k/L, dhai/dedh/saade, Devanagari digits) | 0.943 | **0.842** |
| Dates (explicit, weekday, kal by tense, parson, month end) | 1.000 | **0.833** |
| Document refs (INV/CN/DC, UTR, NEFT) | 1.000 | **0.750** |
| Quantities (number + carton/peti/box/bag) | 0.778 | **1.000** |
| Message type, accuracy (6 classes) | 0.95 | **0.375** |
Held-out misses: "aaj" (today) and "Paanch"/"teen lakh" are not covered; a cheque number was read as an amount; DN-77 (debit note) was not recognised. Type rules break on any phrasing they weren't written for. **Conclusion:** deterministic normalisation of numbers and dates is a strong, cheap baseline. Message-type classification needs a model. X3 must beat 0.375 on held-out.
Not covered by rules: party names, technical entities, commitment and ambiguity flags.

### Indian PII (`results/baseline_pii.json`, 48 lines, 37 gold spans)
| Detector | Precision | Recall | F1 | Negatives falsely flagged |
|---|---|---|---|---|
| Regex only | 0.897 | 0.946 | 0.921 | 4/18 |
| Regex + checksum (Aadhaar Verhoeff, GSTIN mod-36) | **0.972** | 0.946 | **0.959** | **1/18** |
- The checksum removed 3 of 4 false alarms: 12-digit order, tracking and UTR numbers that look like Aadhaar.
- Remaining false alarm: a 10-digit run id that matches a mobile-number pattern.
- Misses: both person names (regex cannot find names).
- Latency ≈ 0.01 ms per line.
X6 must show what a model adds: names, context, unseen formats.

### Kapso receiver (local mock, `results/kapso_mock_results.json`)
11/11 contract cases behave as documented: valid HMAC accepted, tampered or wrong-secret rejected (401), duplicate idempotency key acknowledged without reprocessing, audio `kapso.transcript` read, image `media_data` read, `history_sync` origin flagged, batch envelope unpacked, 2 failures then recovery within the 3-attempt schedule, 3 failures → event lost. **This tests our code against the docs, not Kapso itself.**

## How to fill this file after a paid run
Copy status and headline metrics from `results/exp_<ID>_<stamp>.json` and spend from `results/run_summary_<stamp>.json`. Do not round in a favourable direction. Do not drop FAILED rows. Keep R2's `worsened` list.
