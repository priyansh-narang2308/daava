# Evaluation & Benchmarks

Sources (2026-11-17): `/docs/examples/benchmark`, `/models` per-model measures, `/serverless` comparison table, cookbook READMEs and selfcheck files.

## Published numbers worth citing (all Superlinked-measured; not independently verified)
| Claim | Value | Source |
|---|---|---|
| Rerank "right doc first" | Qwen3-Reranker-4B 0.912 vs Voyage rerank-3 0.926, Cohere Rerank 4 Pro 0.842, Claude Haiku 5.5 0.838 (499 questions) | /serverless |
| Retrieval pipeline on 1,854 10-K queries | dual-MV + CE rerank NDCG@10 0.621 vs dense 0.396 vs BM25 0.185 | /docs/examples/benchmark |
| PII masking | pii-redact 90.9% | /models |
| Tool calls | GLM-5.3-Flash 91.6% of 600 | /models |
| Coding cascade | $0.22–0.25/run vs $0.57–0.61 Claude-only, same tests passed | cookbook route_coding_tasks |
| Cold start | median 85 s | cookbook why_sie |

## Our evaluation plan (to build Day 1–2, show in demo)
| Layer | Metric | Gold set |
|---|---|---|
| ASR (Hindi/Hinglish voice notes) | WER/CER on 20 clips; numeric-entity accuracy (amounts, dates) separately | Self-recorded clips, transcribed by team |
| OCR (challans/invoices) | field-level exact match on amount, date, invoice no., GSTIN | 15 photographed documents (synthetic, printed & handwritten) |
| Message-type decision | accuracy, macro-F1, abstention rate, accuracy-when-not-abstaining | 150 labelled Hinglish/English chat lines |
| Field extraction | precision/recall per field; % values verified as substrings | same 150 |
| Linking (message → invoice) | top-1 accuracy, MRR | 60 pairs |
| End-to-end ledger | % of final balances/commitments correct vs hand-built truth; # conflicts surfaced | 3 synthetic supplier–buyer histories (≈300 messages) |
| Agent actions | % drafted follow-ups approved unedited by a native speaker; # unsafe actions blocked by guard | 30 drafts |
| Cost/latency | credits and ms per message, per full reconciliation | logged by wrapper |
| Track 2 (if chosen) | failure-class accuracy; correct culprit commit in top-3; fix verified by re-run | 40 seeded CI failures in a demo repo |

Report misses honestly, cookbook-style ("27 of 30 came out as expected; the 3 misses were …").
