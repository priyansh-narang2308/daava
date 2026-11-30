# Superlinked SIE: Deep Dive (iteration 2)

## Sources
| Source | URL | Accessed |
|---|---|---|
| Model catalogue | https://superlinked.com/models (saved: `_sources/event/sl_models.txt`, re-parsed today) | 2026-11-17 |
| Docs dump | `_sources/llms-full.txt` (from https://superlinked.com/docs/llms-full.txt, 1.06 MB, 82 pages) | 2026-11-17 |
| Docs dump today | The same URL now returns a 79-byte response, so the saved dump is the reference | 2026-11-17 |
| Cookbook | https://github.com/superlinked/cookbook (local clone pulled today; latest commit 2026-11-17 "docs(why_sie): mention SIE v0.11.1's placement planner") | 2026-11-17 |

**Not done:** no live SIE call (no `SIE_API_KEY` in this environment; user authorization to spend credits not given). Everything below is from documentation and catalogue text; nothing has been measured. Experiments are in 02.

## 1. Documentation coverage register: changes since iteration 1
Iteration 1's register (`superlinked/02_DOCUMENTATION_COVERAGE.md`) lists all 82 pages. The page set is unchanged (titles in the saved dump match the outline). Status changes this iteration:

| Page | Old status | New status | New findings |
|---|---|---|---|
| Cold starts and SIE Relay | Partial (as "Overview / Scale-from-Zero") | **Read** | Serverless scales to zero. On cold start, **generation and extraction** requests *may* be answered by a "vetted inference partner" (SIE Relay) at the same price. Embedding and rerank are never relayed. Opt out per client with `remote="forbid"` (header `X-SIE-Remote: forbid`) or org-wide. Grammar-constrained structured output and batch jobs are never relayed. Some models are "Served by SIE Relay" only. Headers `X-SIE-Served-By`, `X-SIE-Upstream`, `X-SIE-Fallback-Reason`; SDK ≥0.10.0 exposes them as `result["request"]` |
| Python SDK Reference | Read | Read (re-checked) | Constructor: `timeout_s=30`, `api_key`, `remote`, `max_connections`. `extract(..., labels=, output_schema=, options=)`. `generate(..., max_new_tokens=…)` (required), plus `grammar`, `seed`, `images`, `lora_adapter` |
| TypeScript SDK Reference | Partial | **Read (constructor, errors)** | `npm install @superlinked/sie-sdk`. Options: `timeout` (ms, default 30000), `apiKey`, `waitForCapacity` (default true), `provisionTimeout` (default 900000 ms). `result.request.servedBy` |
| Usage and token counting | Partial | **Read (sections on extract/audio)** | Extract responses do **not** carry an aggregate `usage` block through the gateway. Whisper audio duration is computed from samples, not reported as a public usage field, so **cost per call has to be estimated client-side** from catalogue prices |
| Error classes (in SDK refs) | Read | Read | `PROVISIONING` 503 with `Retry-After: 60`; `MODEL_LOADING`; `MODEL_LOAD_FAILED` 502 (permanent); `RESOURCE_EXHAUSTED` with `max_oom_retries` |

Pages still not read in full: deployment (Kubernetes per cloud, GitOps, air-gapped, upgrade runbook), integrations (Chroma, CrewAI, DSPy, Haystack, LanceDB, LangChain, LlamaIndex, Qdrant, Weaviate), migration guides, LoRA, bundles, gateway, custom evals. **None of these is on the critical path** for a 7-day Serverless build. Read "Custom Evals" and "Quality Evaluation" before building an evaluation harness.

## 2. What is on Serverless (the part that matters for a 7-day build)
The catalogue lists 150 models, of which 46 are "On Serverless". The table covers the ones relevant to our candidates. A price means Serverless; "Run in your cloud" means self-host only (SIE Local or Cluster).

| Job | On Serverless (price on catalogue, 10 Nov 2026 list) | Self-host only (examples) |
|---|---|---|
| Chat / tools / structured output | `Qwen/Qwen3.8-27B-FP8` ($0.25 in / $2.75 out per 1M tok), `zai-org/GLM-5.3-Flash` ($0.15/$0.50), `google/gemma-4-31B-it` ($0.45/$1.50; see audit Q4), `Qwen/Qwen3.5-4B`, DeepSeek V4.1 Flash | Qwen3 4B Instruct, Qwen3.6 27B |
| Translation | `tencent/Hy-MT2-1.8B`, `google/madlad400-3b-mt` | — |
| Classify / decide | `fastino/GLiNER2.5-Decide` ($0.28 per 1M tok, 13.1 ms/message), `MoritzLaurer/deberta-v3-large-zeroshot-v2.0`, `knowledgator/gliclass-instruct-large-v1.0`, `vllm-sr/d3-ultra` | gliclass large/small, bart-large-mnli |
| OCR / doc → markdown | `lightonai/LightOnOCR-3-4B`, `zai-org/GLM-OCR` ($0.25/1k images), LightOnOCR 2 1B, docling | MinerU2.5, PaddleOCR VL |
| Speech to text | `openai/whisper-large-v3-turbo` ($0.00276/min), `nvidia/parakeet-tdt-0.6b-v3` (25 European languages only, per changelog) | — (granite-speech-5.0-2b appears in the changelog; not in catalogue speech list) |
| Detect / image | `facebook/sam3`, grounding-dino-base, owlv2-base, `google/siglip-so400m-patch14-384`, siglip2-base | Florence 2, CLIP variants |
| Guardrails | `Qwen/Qwen3Guard-Gen-4B`, `fastino/gliguard-LLMGuardrails-300M`, `ibm-granite/granite-guardian-3.0-2b` | — |
| PII | `superlinked/pii-redact` (61 ms/doc, 90.9% on their 660-doc set), `numind/NuNER_Zero`, `urchade/gliner_multi_pii-v1` | — |
| Relations / schema | `knowledgator/gliner-relex-large-v1.0`, `fastino/gliner2-large-v1`, `fastino/gliner2-base-v1` | glirel |
| Dense search | `Qwen/Qwen3-Embedding-4B` ($0.06/1M tok), `BAAI/bge-m3`, `Snowflake/snowflake-arctic-embed-l-v2.0`, tencent R3 embedding | **multilingual-e5-large(-instruct)**, Qwen3-Embedding-0.6B/8B, stella, gte-multilingual |
| Rerank | `Qwen/Qwen3-Reranker-4B` (55 ms/query), `Qwen3-Reranker-0.6B`, `BAAI/bge-m3` (pairs), `Qwen3-VL-Reranker-2B` (images), GTE-ModernColBERT, R3 rerank | **`BAAI/bge-reranker-v2-m3`**, mxbai-rerank, jina-reranker-v2-multilingual |
| Multivector | `lightonai/GTE-ModernColBERT-v1`, `bge-m3` | jina-colbert-v2, mLateOn |
| Sparse | opensearch doc-v3-gte, `bge-m3`, Splade PP en v2 | splade-v3 |
| Visual doc search | `TomoroAI/tomoro-colqwen3-embed-4b` | colpali, colqwen2.5 |

**Multilingual on Serverless:** the realistic multilingual stack is `bge-m3` (dense + sparse + multivector + rerank, 100+ languages per docs), `Qwen3-Embedding-4B`, `Qwen3-Reranker-4B`, `gliner_multi-v2.1` (NER), `whisper-large-v3-turbo` (ASR) and `Hy-MT2` / MADLAD (translation). **None of these has published Hinglish or romanized-Hindi results in SIE's materials.** Assume nothing until measured.

## 3. Capabilities in depth
### Encode
- `encode(model, items, output_types=['dense','sparse','multivector'], is_query=, instruction=, output_dtype='float32'|'float16'|'int8'|'binary')`. One call to `bge-m3` can return all three output types, so hybrid retrieval needs only one model (docs "Choosing a Model").
- Quantization is via `output_dtype` (int8/binary): it saves storage, not inference cost.
- Multimodal: SigLIP / Qwen3-VL-Embedding take images; ColQwen3 does visual page retrieval.
- ColBERT: encode with `is_query=True` for queries, then compute MaxSim client-side (SDK scoring utilities) or call `score`.
- Our use: link messages ↔ invoices (dense + sparse for invoice numbers / GSTINs); code ↔ telemetry linking in Track 2.

### Score
- `score(model, query, items)` returns sorted `{rank, score}`; cross-encoder or late-interaction.
- Latency/accuracy: Qwen3-Reranker-4B is 0.697 nDCG@10 on AskUbuntu at 55 ms/query (catalogue); 0.6B is 0.670 and cheaper. Iteration 1 warned about score crowding on 0.6B (cookbook observation).
- Our use: "which evidence supports this ledger difference", "which code location emitted this leaked log line".

### Extract
- Single primitive for NER (`labels`), schema extraction (`output_schema`, GLiNER2), typed decisions (Decide `choice` schema with `criteria`; returns per-label probabilities), OCR (`Item(images=[png])` → `markdown` entity), ASR (`Item(audio={"data","format"})`, `options={"timestamp_granularities":["segment"]}`), PII, relations, detection.
- Decide is **text-only** (400 on images/audio/tools). Long text is windowed; the cookbook max-merges per-window probabilities.
- Our use: perception layer for every candidate.

### Generate
- `generate(model, prompt, max_new_tokens=…, grammar=…, seed=…, images=…)`, plus an OpenAI-compatible `/v1/chat/completions` with tool calling (iteration 1, superlinked/06).
- **Grammar-constrained output is never relayed**, which also makes it the privacy-safe path during cold starts.
- Our use: bounded drafting (follow-up text, patch candidates) behind deterministic validation; the frontier model (Claude) keeps planning.

## 4. Operations
| Topic | Finding | Source |
|---|---|---|
| Deployment modes | Serverless (pay per call), Native/Cluster (Terraform for AWS/GCP/Azure/Alibaba, Apache-2.0), Local (`docker run --gpus all … sie-server:latest-cuda12-default`; Mac: `pip install "sie-server[local]"`, MLX for generation) | catalogue footer; Quickstart |
| Auth | `SIE_API_KEY` as bearer token; default base URL `https://api.superlinked.com` (cookbook `make_client()`) | cookbook recipes |
| Free credits | "$20 Free credits … no credit card required … apply for $500 more"; separate "inference grant" form | catalogue footer |
| Cold start | Minutes on first call (AGENTS.md: "The first call can wait minutes"); iteration 1 measured median 85 s from the cookbook's `why_sie` data | AGENTS.md; superlinked/09 |
| Retries | SDK waits for capacity by default (`wait_for_capacity=True`, provision timeout 900 s). 503 `PROVISIONING` has `Retry-After: 60` | SDK refs |
| Batching | Pass a list of Items per call; separate batch/jobs APIs exist (refuse Relay-only models) | Relay page |
| Cost telemetry | Not returned for extract; compute client-side | Usage page |
| Privacy | Relay may send extraction/generation text to partners during cold starts; partners "keep no copy" (their statement). For PII-bearing inputs set `remote="forbid"` and accept the wait | Relay page |

## 5. Implications for our design
1. Build a thin client wrapper that always records `served_by`, `upstream`, latency, and an estimated cost per call. That gives honest SIE numbers on a metrics page (H5).
2. Use `remote="forbid"` for any call carrying personal or financial data. Pre-warm models before the demo, because forbidding Relay means waiting out the cold start.
3. Prefer Serverless-available models in the plan. Mark any self-host-only model as optional.
4. Use one multilingual workhorse (`bge-m3`) for dense, sparse and pair scoring before adding more models. Add a model only when the ablation (04) shows it pays.
