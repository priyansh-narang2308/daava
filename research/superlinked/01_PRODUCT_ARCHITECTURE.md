# SIE — Product Architecture

Accessed 2026-11-17. Primary sources: `superlinked.com/llms-full.txt` (full docs dump, 82 pages, saved at `research/_sources/llms-full.txt`), `superlinked.com/docs/engine/architecture`, `superlinked.com/docs/engine` (request lifecycle), `superlinked.com/docs/cloud/sie-relay`, `superlinked.com/serverless`, and the `superlinked/sie` repo (cloned at `research/_sources/sie`, HEAD 2026-11-16).

Labels: **[DOC]** = stated in official docs. **[SRC]** = seen in repo/config. **[INFER]** = our interpretation.

## 1. What is what

| Thing | What it is | What it is NOT | Relevance to us |
|---|---|---|---|
| **SIE (Superlinked Inference Engine)** | Open-source inference server for *small* models: encoders, rerankers, extractors (NER/OCR/ASR/detection/decisions), and generation models. Four primitives: `encode`, `score`, `extract`, `generate`. 150 models on the public catalog page; 226 config files in the repo. [DOC][SRC] | Not a vector DB. Not an agent framework. It does not run your tools (tool calling returns `tool_calls`; your code executes). [DOC] | This is "SIE" in the hackathon brief. |
| **SIE Serverless** | Managed, pay-per-call hosting at `https://api.superlinked.com/v1`, keys `sk-sie-…` from `console.superlinked.com`. Dedicated GPU capacity that scales to zero; **SIE Relay** answers generation/extraction requests via partners during cold starts. 46 of 150 catalog models are "On Serverless". Sign-up says "no credit card required". [DOC] | Free credit amount is **not stated** in anything we read. | Most practical path for a 7-day build (cookbook defaults to it). |
| **SIE Local** | `pip install "sie-server[local]" && sie-server serve` (Apple Silicon, torch-MPS for encode/score; MLX for generation on a separate port) or `docker run ghcr.io/superlinked/sie-server:latest-cpu-default` / `latest-cuda12-default` / `latest-cuda12-sglang`. [DOC] | Many extract models (OCR VLMs, Parakeet, GLiNER2.5) live in non-default bundles (`sglang-vision-extract`, `transformers5`) → separate images. | Useful fallback for embeddings/rerank on a laptop. |
| **SIE Cluster** | Kubernetes: Rust `sie-gateway` → NATS JetStream → per-pod `sie-server-sidecar` (Rust, batching) → UDS IPC → Python `sie-server` adapter process. `sie-config` = single-writer config control plane. KEDA autoscaling, Helm chart, Terraform for AWS/GCP/Azure. [DOC] | Not needed for the hackathon. | Only as an architecture talking point. |
| **Superlinked framework** | Older higher-level Python SDK for multi-attribute vector search/recsys; "SIE is the inference layer underneath it". [DOC FAQ] | Not what the hackathon is about. | Ignore. |
| **Native inference** | Superlinked-supported SIE in your own clusters. [marketing page] | — | Ignore. |

## 2. Architecture (from docs)

```mermaid
flowchart LR
  subgraph Client
    SDK[sie-sdk Python/TS<br/>msgpack, wait_for_capacity, pools]
    OAI[OpenAI / Anthropic SDK<br/>/v1/chat/completions, /v1/messages, /v1/embeddings, /v1/decisions]
  end
  SDK --> GW
  OAI --> GW
  subgraph Cluster["SIE Cluster / Serverless"]
    GW[sie-gateway (Rust, stateless)<br/>resolve model→bundle→pool<br/>503 PROVISIONING + Retry-After]
    NATS[(NATS JetStream<br/>per-pool stream)]
    subgraph Pod["GPU worker pod"]
      SC[sie-server-sidecar (Rust)<br/>batch by model+op+LoRA]
      PY[sie-server adapter (Python)<br/>model registry, LRU eviction,<br/>PyTorch / FlashAttn / SGLang / CTranslate2]
    end
    CFG[sie-config<br/>single writer, POST /v1/configs/models]
    RELAY[SIE Relay partner<br/>(gen + extract only, cold start)]
  end
  GW --> NATS --> SC -- UDS IPC --> PY
  PY -- result --> GW
  CFG -- config deltas --> GW
  CFG -- deltas --> SC
  GW -. cold model .-> RELAY
```

Single-server mode collapses all of this into one `sie-server` process on port 8080. [DOC]

## 3. Request lifecycle [DOC: /docs/engine]
1. **Preprocess** — tokenize (sequence lengths feed the cost model), resize/normalize images, prepare audio.
2. **Cost-based batching** — cost ∝ seq_len²; batches pad only to the batch max; cross-request batching (concurrent requests share a forward pass). Cluster: sidecar batches by `(model, operation, LoRA key)`.
3. **GPU inference** — engine chosen per model by adapter (PyTorch, Flash Attention, SGLang, MLX on Mac, CTranslate2 for MADLAD).
4. **Postprocess** — MUVERA (multivector → fixed-dim dense), quantization (int8/uint8/binary/float16).
5. **Response** — includes `timing` {`total_ms`, `queue_ms`, `tokenization_ms`, `inference_ms`, `postprocessing_ms`}; Serverless replies also carry request metadata (`served_by`, `upstream`, `fallback_reason`) and credit metadata (`credits_debited_decimal`, seen in cookbook `sie_calls.py`).

## 4. Model loading, switching, eviction [DOC]
- Models load on first request (weights from local disk cache → cluster cache S3/GCS → Hugging Face Hub).
- LRU eviction when GPU memory crosses `SIE_MEMORY_PRESSURE_THRESHOLD_PERCENT` (min 50%); large-VRAM models favoured for eviction.
- **Bundles** = Docker images with pinned dependency sets: `default`, `transformers5` (SAM 3, Parakeet, GLiNER2.5, GLiGuard, privacy filters), `sglang`, `sglang-embedding`, `sglang-vision-extract`, `sglang-cu130` (large chat models). A model is only reachable on a server/pool running its bundle.
- **Profiles** = named option bundles selected by `model:profile` (e.g. `jinaai/jina-colbert-v2:muvera`, `Qwen/Qwen3.5-4B:long-context`, `docling:ocr`).
- **LoRA** = declared per profile, selected per request with `lora_adapter`; cold adapter → `503 LORA_LOADING`.
- **Config API** = add models/profiles at runtime (append-only; adapter must already exist in a bundle).

## 5. Interfaces
Native: `POST /v1/{encode|score|extract|generate}/{model}` (msgpack default, JSON with `Accept: application/json`). OpenAI-compatible: `/v1/embeddings`, `/v1/chat/completions` (tools, `response_format`, streaming), `/v1/completions`, `/v1/responses`, `/v1/rerank`, `/v1/audio/transcriptions`. Anthropic Messages at `/v1/messages` (v0.11.0). OpenAI Decisions at `/v1/decisions` and TypeSafe System One compatibility. Health: `/healthz`, `/readyz`, `/livez`. [DOC]

## 6. Operational limitations that matter to a hackathon
| Limitation | Source | Mitigation |
|---|---|---|
| Serverless cold start: median 85 s (57–242 s) for a reranker; 133–182 s for a large gen model on H100 | cookbook `why_sie/measure_cold_starts_and_bursts` README | Warm every model we demo 10 min before judging; SDK `wait_for_capacity=True` (default 900 s budget). |
| Embedding/rerank requests are **never relayed**; they wait for capacity | DOC sie-relay | Same — pre-warm. |
| Some models not on Serverless ("Run in your cloud") | models page | Pick only Serverless models (list in 07_MODEL_CATALOG). |
| `gemma-4-31B-it` returned "Generation route is unavailable" on Serverless (cookbook, Nov 2026) | cookbook MODELS.md | Default to `Qwen/Qwen3.8-27B-FP8` / `Qwen/Qwen3.5-4B` for SIE generation. |
| GLiNER2 `output_schema` returns HTTP 500 when nothing found (Serverless) | cookbook `turn_messages_into_actions/recipe.py` comment | Treat 500 on schema extraction as "empty", as the cookbook does. |
| Tool-call arguments are **not** validated against your schema | DOC tool-calling | Validate with `jsonschema` before executing. |
| Small decision/NER models have ~512–2048-token windows | rules.yaml in cookbook; model YAMLs | Window long texts (cookbook pattern: 120–180-word windows with overlap). |
| No explicit Indic-language claims in model configs | grep of `sie/packages/sie_server/models` | **Hands-on test Hindi/Hinglish before committing** (see 03/05). |

## 7. Where SIE sits in *our* architecture [INFER]
SIE = the agent's **perception and judgement organs** (hear, read, see, classify, retrieve, rank, redact, guard). Frontier LLM (Claude via Anthropic API — exactly what all five cookbook agentic recipes do) = **planner**. Python = **verifier and state** (ledgers, arithmetic, rules). This three-layer split is the cookbook's own philosophy ("Workflow or agent?" section of cookbook README) and matches the event text: "Combine frontier LLMs for planning and reasoning with Superlinked's SIE for supporting capabilities".
