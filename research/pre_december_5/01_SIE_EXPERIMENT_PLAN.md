# 01: SIE Experiment Plan

Runner: `experiments/sie_validation.py` (extends `iteration_2/superlinked/experiments/sie_validation.py`, which stays unchanged).
All data is fictional and lives in `experiments/data/`. Every threshold below is written before any SIE call is made.

## Budget and billing rules
| Rule | How enforced |
|---|---|
| Promotional credit only; hard ceiling $20; initial target ≈ $5 | `--budget-usd` default 5; values > 20 are refused by the CLI |
| Verify balance, card status, auto top-up **before** any paid call | Not possible from code (no balance API). **The user confirms in the Superlinked console.** No paid run happens until then. |
| Estimate each experiment's cost | `--dry-run` counts calls × catalogue price. Latest dry run: **353 calls, $0.033** |
| Track actual spend | Sum of `request.credits_debited` (SDK's "exact committed debit") per call, logged in `results/calls_*.jsonl` |
| Credit → USD | Undocumented. `PRE` asks the free `/v1/estimate` endpoint for applied rates and derives USD/credit against the catalogue price. If that fails, report raw credits and use catalogue USD for the cap. |
| Stop when over budget | Pre-call check (estimate) + post-call check (reported debit) → status BLOCKED with reason "budget stop" |
| No partner relay for personal-data-shaped text | `remote="forbid"` client for X1, X3, X4, X6, X7 |
| No redundant runs | Each experiment runs once per dataset version; reruns only after a code fix, noted in `02` |

## Catalogue prices used for estimates (superlinked.com/models, read 2026-11-10, unchanged 2026-11-19)
Qwen3-Embedding-4B $0.06/1M tok · arctic-embed-l-v2.0 $0.0377/1M · Qwen3-Reranker-4B $0.0425/1M · Reranker-0.6B $0.017/1M · GLiNER2.5-Decide $0.28/1M · deberta-v3-large-zeroshot $0.129/1M · gliner2-large $0.186/1M · pii-redact $0.08/1M · gliner_multi_pii $0.04/1M · whisper-large-v3-turbo $0.00276/audio-min · Hy-MT2 $3.15/1M chars · GLM-OCR $0.25/1k photos · Qwen3Guard $24.39/1M checks. **bge-m3: price not shown on the saved page**; estimated at $0.06/1M and quoted by `PRE`.

## Experiments
| ID | Question | Data | Models | Pass rule (pre-registered) | Est. cost |
|---|---|---|---|---|---|
| PRE | Are the models listed? What does the gateway quote? | — | `list_models`, `/v1/estimate` (free) | Key models listed | $0 |
| R1 | Do embeddings beat BM25, esp. cross-script (Devanagari ↔ Hinglish ↔ English)? | 36 docs, 22 queries (16 en, 4 Hinglish, 2 Devanagari), graded relevance | bge-m3 dense+sparse, Qwen3-Emb-4B, arctic-l-v2; + BM25 RRF hybrids | PASS: best NDCG@5 ≥ BM25 + 0.05 **and** Hindi or Hinglish Recall@5 improves. FAIL: no gain | < $0.001 |
| R2 | Does reranking top-10 help, and where does it hurt? | same | Qwen3-Reranker-4B, 0.6B | PASS: NDCG@5 +0.03 and ≤ 20% of queries worse. Every worsened query is listed | < $0.001 |
| X3 (+X3b) | Can a decision model classify Hinglish trade messages into 6 types? Is confidence informative? | 40 dev + 16 held-out lines | GLiNER2.5-Decide, DeBERTa-v3-large zero-shot; keyword rules as baseline | PASS: held-out ≥ 0.75 and Hinglish ≥ 0.70. FAIL: not better than rules on held-out (0.375) | ≈ $0.002 |
| X4 (+X4b) | Does gliner2 extraction add value over rules? Is a hybrid best? | same 56 lines with gold fields | gliner2-large-v1; hybrid = rules first, model fills gaps + parties/tech entities | PASS: hybrid ≥ rules + 0.05 mean F1 on held-out, or party F1 ≥ 0.7 | ≈ $0.002 |
| X6 | Does SIE PII detection cover Indian identifiers? Is a hybrid better? | 48 lines (30 positive, 18 hard negatives, 37 gold spans) | pii-redact, gliner_multi_pii-v1; regex+checksum; hybrid | Model alone PASS: span recall ≥ 0.90. FAIL: > 0.10 below regex+checksum | < $0.001 |
| X1 / X1b | Whisper on real Hinglish voice notes; language-hint probe | team recordings (protocol ready, **none yet**) | whisper-large-v3-turbo | PASS: WER ≤ 0.25 and amount-exact ≥ 0.8 on ≥ 20 real clips | ≈ $0.02 |
| X1S | Pipeline smoke test only | 6 macOS TTS clips (labelled synthetic) | same | Always INCONCLUSIVE by design | < $0.001 |
| X2 | Translate-then-classify for Hindi/Hinglish | 24 lines | Hy-MT2-1.8B → Decide | Descriptive; compared with X3 | ≈ $0.001 |
| X7 | OCR plumbing on a printed invoice | 1 synthetic PNG | GLM-OCR | Descriptive; says nothing about photos/handwriting | < $0.001 |
| X9 | Does a guard model flag business-logic injection in chat? | 8 hand-written lines | Qwen3Guard-Gen-4B | Descriptive (n=8) | < $0.001 |
| X10 | Small generate check (opt-in) | 8 held-out lines | Qwen3.8-27B-FP8 | Descriptive | ≈ $0.002 |

The dataset is small on purpose (credits, honesty). **No result from this plan may be described as "validated in general".** A PASS means "worked on this small fictional set and is worth building on". A FAIL means "do not rely on it without a different design".

## Order of execution
1. User confirms console balance/card/top-up and puts the key in `experiments/.env`, which must never be committed or zipped.
2. `uv run --python 3.12 --with sie-sdk==0.11.1 sie_validation.py --budget-usd 5 PRE` → check listing, quotes and USD/credit.
3. `... R1 R2 X3 X4 X6 X1S X7 X9` → read `results/run_summary_*.json`; compare `credits_debited_sum` with the console.
4. After team recordings exist: `... X1 X1b`.
5. Optional: `X2`, `X10 --include-generate`.
6. Record outcomes in `02_SIE_EXPERIMENT_RESULTS.md` and `03_SIE_CAPABILITY_MATRIX.md`; do not edit numbers by hand.
