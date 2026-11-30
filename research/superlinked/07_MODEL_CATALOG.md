# Model Catalog — Selection Matrix

Sources: `superlinked.com/models` (150 models, 46 "On Serverless", accessed 2026-11-17; saved `research/_sources/event/sl_models.txt`), repo `sie/packages/sie_server/models/*.yaml` (226 configs), cookbook MODELS.md. Prices are Serverless list prices as shown on the page that day; re-check before relying on them.

## Track 1 (India SMB, multilingual) — recommended picks
| Job | Primary | Fallback | Confidence / test needed |
|---|---|---|---|
| Hindi/Hinglish voice notes → text | `openai/whisper-large-v3-turbo` (Serverless, $0.00276/min) | `ibm-granite/granite-speech-5.0-2b` (languages unverified) | **Test Day 1**. Parakeet is European-only → do not use |
| Challan/bill photo → text | `lightonai/LightOnOCR-3-4B` | `zai-org/GLM-OCR` (cheap photos), `docling:ocr` | **Test** on Devanagari + handwritten |
| Message type (order / promise-to-pay / dispute / price talk / payment confirmation / chit-chat) | `fastino/GLiNER2.5-Decide` (or `-multi-Decide` if on Serverless) | `MoritzLaurer/deberta-v3-large-zeroshot-v2.0`; fine-tuned GLiClass (cookbook fine_tuning) | **Test** on romanized Hinglish |
| Typed fields (amount, date, item, qty, rate, party, invoice ref) | `fastino/gliner2-large-v1` | `urchade/gliner_multi-v2.1` labels | Test; Python normalizes "kal", "agle hafte", "dhai hazaar" |
| Relations (who owes whom, which invoice disputed) | `knowledgator/gliner-relex-large-v1.0` | LLM on redacted text | Optional |
| Linking messages ↔ invoices/orders | `BAAI/bge-m3` dense+sparse | `Qwen/Qwen3-Embedding-4B` | Test |
| Evidence ranking | `BAAI/bge-reranker-v2-m3` (multilingual) | `Qwen/Qwen3-Reranker-4B` | Test |
| PII mask before Claude | `superlinked/pii-redact` | `urchade/gliner_multi_pii-v1` | Indian phone/UPI patterns → add regex |
| Hindi → English normalization (optional) | `tencent/Hy-MT2-1.8B` | `google/madlad400-3b-mt` | Optional |
| Draft Hinglish follow-ups (bounded) | `Qwen/Qwen3.8-27B-FP8` | Claude | Quality check by native speaker |
| Guard inbound text | `Qwen/Qwen3Guard-Gen-4B` | GLiGuard | — |

## Track 2 (agentic engineering) — recommended picks
| Job | Primary | Fallback |
|---|---|---|
| Failure/log/ticket embeddings | `Qwen/Qwen3-Embedding-4B` | `bge-m3` (sparse for identifiers) |
| Rerank commits/tests/docs vs failure | `Qwen/Qwen3-Reranker-4B` | `mxbai-rerank-large-v2` (self-host) |
| Classify failure (flaky / infra / dependency / real regression / test bug) | `fastino/GLiNER2.5-Decide` | DeBERTa zero-shot; fine-tuned GLiClass |
| Extract test names, files, error types, versions | `fastino/gliner2-large-v1`, `numind/NuNER_Zero` | regex first |
| Secret redaction in logs | `superlinked/pii-redact` + regex | — |
| Cheap fix attempts | `Qwen/Qwen3.8-27B-FP8`, `zai-org/GLM-5.3-Flash` | Claude |
| Guard repo text (prompt injection in issues/PRs) | `Qwen/Qwen3Guard-Gen-4B`, GLiNER2.5-Decide injection question (cookbook P8) | — |

## Models to avoid for us
`nvidia/parakeet-tdt-0.6b-v3` (no Hindi) · `google/gemma-4-31B-it` on Serverless (route unavailable per cookbook) · `Qwen3-Reranker-0.6B` (score crowding) · MUVERA/ColPali (storage/complexity without demo payoff).
