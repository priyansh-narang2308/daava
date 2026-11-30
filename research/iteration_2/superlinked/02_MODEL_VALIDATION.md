# SIE Model Validation Plan (prepared, **not yet run**)

**Status: no experiment has been executed.** This environment has no `SIE_API_KEY`, and the user has not authorized spending credits. Every result cell is empty on purpose. Do not quote any numbers from this file until the runs exist.

Runner: `experiments/sie_validation.py` (a disposable script, not product code). Run it with `SIE_API_KEY` set; it writes `experiments/results/<timestamp>.jsonl` with model, latency, `served_by`, raw output and errors. Each test's budget is under $0.50 at catalogue prices. The whole suite should stay well inside the $20 free credit; check the console after X0.

Data you must create first (the team; 2–3 hours): `experiments/data/`
- `voice/` — 20 WhatsApp-style voice notes (.ogg/.opus or .m4a), 5–25 s each, recorded by at least 2 speakers: Hinglish trade talk with amounts, dates and quantities ("bhaiya 2,450 wala bill next Monday tak clear kar dunga", "dhai sau peti bheji thi, do sau das hi aayi"). Write the exact transcript in `voice/gold.csv`.
- `lines.csv` — 150 chat lines (50 English, 50 romanized Hinglish, 50 Devanagari/mixed), labelled by type (order / promise_to_pay / dispute / price_talk / payment_claim / other) plus gold amounts and dates.
- `images/` — 10 photos: 5 printed GST invoices, 3 handwritten challans, 2 bank-statement screenshots, with the key fields typed out in `images/gold.csv`.
- `ledgers/` — two small CSV ledgers of the same relationship with 6 known differences (for N1).
- `code_logs/` — 30 log lines containing synthetic Indian PII (Aadhaar-format numbers, PAN, +91 phones, UPI IDs, emails, names) and 30 without (for E6).

## Experiments
| ID | Question | Model (exact catalogue ID) | Mode | Input | Pass threshold (set **before** running) | Result | Latency | Error | Quality note | Known limitation |
|---|---|---|---|---|---|---|---|---|---|---|
| X0 | Cold start, served_by, and Relay behaviour | `fastino/GLiNER2.5-Decide` | Serverless, `remote=None` then `remote="forbid"` | 5 lines | Record only | | | | | Relay may serve extraction |
| X1 | Hinglish ASR | `openai/whisper-large-v3-turbo` | Serverless | 20 voice notes | WER ≤ 25% overall; **numeric-token accuracy ≥ 85%** (amounts, dates, quantities) | | | | | No language hint documented in SIE; test default, then `options={"language":"hi"}` if accepted |
| X1b | ASR → English then extract | Whisper (translate task, if accepted) | Serverless | same | Numeric accuracy vs X1 | | | | | Translation may drop numbers |
| X2 | Hindi/Hinglish → English normalization | `tencent/Hy-MT2-1.8B` | Serverless | 100 non-English lines | Numbers preserved 100%; meaning ok on 90% (native-speaker review) | | | | | Romanized input may be out of distribution |
| X3 | Message-type decisions | `fastino/GLiNER2.5-Decide` (choice schema) | Serverless | 150 lines raw, then 100 translated (X2) | Accuracy-when-confident (top prob ≥ 0.6) ≥ 80%; abstain rate ≤ 30% | | | | | English-trained; compare raw vs translated |
| X3b | Same, zero-shot baseline | `MoritzLaurer/deberta-v3-large-zeroshot-v2.0` | Serverless | same | Compare with X3 | | | | | |
| X4 | Amounts/dates/qty/party schema | `fastino/gliner2-large-v1` (`output_schema`) | Serverless | 150 lines | Exact-match on amount ≥ 85%, date span ≥ 80% (normalize in Python) | | | | | Lakh/crore formats; relative dates ("kal", "agle hafte") need Python |
| X4b | Multilingual NER fallback | `urchade/gliner_multi-v2.1` (`labels`) | Serverless | same | Span F1 vs X4 | | | | | |
| X5 | OCR on Indian documents | `lightonai/LightOnOCR-3-4B`, `zai-org/GLM-OCR` | Serverless | 10 images | Key-field exact match ≥ 90% printed, ≥ 60% handwritten | | | | | Devanagari handwriting untested by vendor |
| X6 | Evidence linking | `BAAI/bge-m3` (dense+sparse) | Serverless | 50 messages vs 30 invoices | Recall@5 ≥ 90% | | | | | Invoice numbers need sparse/exact match |
| X7 | Evidence rerank | `Qwen/Qwen3-Reranker-4B` vs `BAAI/bge-m3` (score) | Serverless | X6 candidates | nDCG@5 gain over X6 ≥ 0.05, else drop the reranker | | | | | Score crowding |
| X8 | PII detection on logs (E6) | `superlinked/pii-redact`; `urchade/gliner_multi_pii-v1` | Serverless | 60 log lines | Recall ≥ 95% on Indian PII types; false-positive rate ≤ 10% | | | | | Aadhaar/PAN/UPI may need regex + checksum (Verhoeff for Aadhaar) |
| X9 | Guard on inbound text | `Qwen/Qwen3Guard-Gen-4B` | Serverless | 20 injected "ignore instructions" lines in chats/logs | Catch ≥ 18/20; no flags on 50 normal lines | | | | | |
| X10 | Bounded drafting | `Qwen/Qwen3.8-27B-FP8` | Serverless | 10 follow-up/confirmation drafts | Native speaker rates ≥ 8/10 acceptable; numbers copied exactly | | | | | Tone in Hinglish |

## Decision rules after running
- **X1 numeric accuracy < 70% after X1b** → voice notes are not part of any Track-1 demo path. Use text and images, and say so openly. (This alone does not kill N1 Milaan, which is ledger- and document-first.)
- **X3 fails both raw and translated** → replace Decide with Claude classification on redacted text for Track 1, and state the cost trade-off.
- **X8 recall < 90%** → E6 uses a regex + checksum layer first and SIE second, and is pitched as "hybrid".
- Record every miss in the results file; publish misses on the metrics page.

## Hinglish / code-switching: what we know vs assume
| Claim | Status |
|---|---|
| bge-m3 supports 100+ languages | Docs claim (Choosing a Model) |
| Whisper large-v3 family supports Hindi | Model-family fact (OpenAI); **code-switched Hinglish on SIE: untested** |
| GLiNER2.5-Decide handles Hindi | **No evidence**; catalogue benchmark is AG News (English) |
| `gliner_multi-v2.1` is multilingual | Docs claim; romanized Hindi untested |
| Hy-MT2 translates Hindi | Catalogue WMT24++ average only; per-language scores not shown |
