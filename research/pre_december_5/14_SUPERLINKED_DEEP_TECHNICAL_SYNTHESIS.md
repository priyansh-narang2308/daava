# 14: Superlinked Deep Technical Synthesis

**Document Version:** 1.0.0  
**Status:** Canonical Reference for Infer-a-Thon 2026  
**Audience:** Antigravity & Claude Code Engineering Agents  
**Scope:** Superlinked Inference Engine (SIE), Documentation, Blog Archives, Console/Playground, Model Catalog, Cookbook Architecture, and Dec 5 Handoff Contract.

---

## 1. Executive Architecture Summary

Superlinked Inference Engine (SIE) is an open-source (Apache 2.0), model-agnostic inference platform designed to deploy fleets of small, task-specific open-source models rather than routing all workloads through single large, expensive frontier LLMs. 

### Core Architectural Philosophy
1. **Specialized Models Over Monolithic LLMs:** Open-weight specialized models match or exceed 98% of frontier model quality (e.g., GPT-6.1 Sol) at ~3% of the inference cost when targeted at discrete subtasks.
2. **Workflows Over Unguided Agents:** Deterministic workflows with small models handle 80–90% of business tasks faster, cheaper, and with predictable execution. Autonomous agent loops are reserved for dynamic routing and exception handling.
3. **Four Unified Primitives:** All AI operations reduce to four primitives:
   - `encode`: Dense, sparse (SPLADE/BGE-M3), and multi-vector (ColBERT/ColPali/MUVERA) embeddings.
   - `score`: Cross-encoder reranking and token-level MaxSim late interaction.
   - `extract`: Zero-shot NER (GLiNER), relation extraction (GLiREL), text classification (GLiClass), document OCR (GLM-OCR, LightOnOCR, PaddleOCR-VL, MinerU, Docling), and vision tasks (Florence-2, Grounding DINO).
   - `generate`: Autoregressive generation, OpenAI-compatible `/v1/chat/completions`, grammar-constrained structured output, and function/tool calling.

---

## 2. Deep Dive: The 4 Primitives

### 2.1 `encode`
Generates representations in single or multiple vector spaces simultaneously.
- **Dense:** 384 to 4096 dimensions (`all-MiniLM-L6-v2`, `BAAI/bge-m3`, `stella_en_400M_v5`, `nvidia/NV-Embed-v2`).
- **Sparse:** Vocabulary-mapped token-weight pairs for lexical matching. `BAAI/bge-m3` produces both dense and sparse vectors in a single forward pass. Dedicated models include `naver/splade-v3`.
- **Multi-Vector (Late Interaction):** Produces a matrix of shape `[num_tokens, dim]` (typically 128-dim per token). Queries are expanded with `[MASK]` tokens when `is_query=True` (32 tokens). Documents are not expanded.
- **MUVERA (Multi-Vector Retrieval Algorithm):** Transforms variable-length ColBERT token representations into a single fixed-dimension vector (e.g., 20,480 dims for `jina-colbert-v2:muvera`), allowing late-interaction retrieval quality on standard HNSW indexes without custom vector engine plugins.
- **Quantization:**
  - `float16`: Near-lossless, 2x memory reduction.
  - `int8`: Symmetric per-vector scaling to `[-127, 127]`, 4x memory reduction.
  - `uint8`: Linear mapping to `[0, 255]`, compatible with Qdrant scalar quantization.
  - `binary`: 1-bit per dimension packed into uint8 (32x compression). Scored via Hamming distance (`XOR + popcount`). Used for two-stage candidate retrieval before full-precision reranking.
  - *Constraint:* Sparse indices and values are never quantized to int8/binary; they remain float32 (or float16 if explicitly requested).

### 2.2 `score`
Reranks document candidates against a query.
- **Cross-Encoder Scoring:** Evaluates query-document pairs simultaneously with full cross-attention (`BAAI/bge-reranker-v2-m3`, `mixedbread-ai/mxbai-rerank-large-v2`). Response returns normalized scores and rank ordering.
- **ColBERT MaxSim Scoring:** Computes $\sum_{q \in Q} \max_{d \in D} (q \cdot d)$ directly over pre-computed token matrices without server round-trips via `sie_sdk.scoring.maxsim`.
- **Latency / Quality Trade-off:** Cross-encoders require $N$ forward passes for $N$ candidates (practical budget: 50–200 items). MaxSim reuses stored representations and runs in sub-10ms.

### 2.3 `extract`
Pulls structured entities, classifications, relations, or vision metadata from unstructured text/documents.
- **Zero-Shot NER (GLiNER):** Arbitrary entity types passed via `labels=["person", "invoice_number", "gstin"]` without retraining (`urchade/gliner_multi-v2.1`).
- **Zero-Shot Relation Extraction (GLiREL):** Takes pre-extracted entities in `item.metadata["entities"]` and labels relations (`jackboyla/glirel-large-v0`).
- **Zero-Shot Classification (GLiClass):** Categorizes text with arbitrary classes (`knowledgator/gliclass-base-v1.0`).
  - *Overflow Policy:* GLiClass has a 512-token fused limit. Must configure `overflow_policy="truncate_text"` in production to prevent crashes on long inputs.
- **Document & PDF Parsing:**
  - `docling`: End-to-end PDF/DOCX/HTML parsing into Markdown and JSON tree. Profile `default` uses embedded PDF text; profile `ocr` rasterizes pages and runs OCR.
  - `zai-org/GLM-OCR`: 0.5B vision-language model returning Markdown per page in `entities[0].text`.
  - `lightonai/LightOnOCR-2-1B`: 2.1B Pixtral-encoder + Qwen3-decoder for high-fidelity document OCR.
  - `PaddlePaddle/PaddleOCR-VL-1.5`: 0.9B parameter multilingual model supporting 6 task modes: `ocr`, `table`, `formula`, `chart`, `spotting`, `seal`.
- **Vision Tasks (Florence-2 & Object Detectors):**
  - `microsoft/Florence-2-base`: Prompts via task tokens `<OCR>`, `<OCR_WITH_REGION>`, `<CAPTION>`, `<DETAILED_CAPTION>`, `<OD>`, `<DocVQA>`.
  - `IDEA-Research/grounding-dino-base`: Open-vocabulary bounding-box object detection.

### 2.4 `generate`
Autoregressive generation for chat, coding, and workflow decisions.
- **Engine Backends:** SGLang on CUDA GPUs; Apple MLX on macOS Apple Silicon.
- **OpenAI Compatibility:** Drop-in `/v1/chat/completions`, `/v1/completions`, and `/v1/models`.
- **Tool Calling:** Emits OpenAI-standard `tool_calls` with schema-valid arguments and `finish_reason="tool_calls"`.
- **Grammar & Structured Output:** Native constrained decoding guarantees JSON schema compliance.
- **Served Models:** `Qwen/Qwen3.5-4B`, `Qwen/Qwen3.6-27B`, `Qwen/Qwen3.8-27B-FP8`, `google/gemma-4-e4b-it`.

---

## 3. Bundle Isolation & Container Architecture

To resolve Python dependency conflicts across deep learning libraries, SIE isolates model families into discrete Docker bundles:

| Bundle | Runtime Engine | Key Models / Adapters | Target GPU |
|---|---|---|---|
| `default` | PyTorch SDPA / FlashAttention-2 | BGE-M3, E5, Stella, ColBERT, ColPali, GLiNER, GLiREL, GLiClass, Florence-2, Donut, CLIP, SigLIP, Grounding DINO, SPLADE, Whisper | NVIDIA L4 / T4 (CUDA 12) |
| `sglang` | SGLang 0.4+ | Qwen3.5-4B, Qwen3.6-27B generation, Qwen3Guard, Granite Guardian | NVIDIA L4 / A100 (CUDA 12) |
| `sglang-embedding` | SGLang Embedding Adapter | Qwen3-Embedding-4B, e5-mistral-7b, SFR-Embedding-Mistral (4B+ embedders) | NVIDIA A100 80GB (CUDA 12) |
| `sglang-vision-extract` | SGLang Vision Adapter | LightOnOCR-2-1B, LightOnOCR-3-4B, GLM-OCR, PaddleOCR-VL-1.5 | NVIDIA L4 / A100 (CUDA 12) |
| `sglang-cu130` | SGLang 0.5.20 (CUDA 13) | Gemma 4, Qwen3.8-27B-FP8, Qwen3.5-122B-FP8, GLM-5.3-Flash | NVIDIA H100 / RTX PRO 6000 |
| `transformers5` | HuggingFace Transformers $\ge 5$ | SAM 3, Parakeet-TDT, GLiNER2.5, GLiGuard, PII filters | NVIDIA L4 (CUDA 12) |
| `ctranslate2` | CTranslate2 | MADLAD-400-3B translation | CPU / CUDA 12 |
| `candle` | Rust Candle Engine | Lightweight, fast Rust-native embeddings (`sie-server-rust`) | NVIDIA L4 / CPU |

---

## 4. Engine Internals, Memory Management, & Batching

### 4.1 Cost-Based Dynamic Batching
- Unlike naive request-count batchers, SIE batches inputs by sequence length squared ($\text{cost} \propto \text{tokens}^2$) because transformer self-attention complexity is $O(N^2)$.
- Maximum batch tokens default: 16,384 tokens.
- Dynamic coalescing: `SIE_MAX_BATCH_WAIT_MS` (default 15ms) groups concurrent requests while keeping p95 latency tight.

### 4.2 LRU Memory Eviction
- Multiple models share GPU VRAM concurrently.
- VRAM pressure is continuously monitored via NVML.
- When memory pressure crosses `SIE_MEMORY_PRESSURE_THRESHOLD_PERCENT` (default 95%), the engine automatically unloads the Least Recently Used (LRU) model.
- Model states: `available` $\to$ `loading` $\to$ `loaded` $\to$ `unloading`.

### 4.3 LoRA Adapter Runtime Serving
- Declared in model profiles under `adapter_options.loadtime.lora_paths`.
- Dynamically selected per-request using `options={"lora_adapter": "<name>"}` without reloading the base model.
- Unlisted LoRA paths are rejected for security.

---

## 5. Control Plane, Cluster Operations, & Scale-From-Zero

### 5.1 Clustered Components
- **`sie-gateway`:** Stateless Rust proxy; verifies tokens, handles machine profile routing (`X-SIE-MACHINE-PROFILE: l4`), and queues jobs into NATS JetStream.
- **`sie-config`:** Single-writer authoritative control plane. Handles runtime model additions via append-only Config API (`POST /v1/configs/models`), increments configuration epoch, and publishes notifications over NATS.
- **NATS JetStream:** Message bus providing FIFO delivery, lane queue depth tracking, and health heartbeats.
- **Worker Pods:** Run `sie-server-sidecar` (Rust) beside `sie-server` (Python) over Unix domain socket IPC.

### 5.2 Scale-From-Zero Lifecycle (KEDA)
- Worker pods can scale to 0 replicas during idle periods.
- When a request arrives at an idle cluster:
  1. Gateway returns `503 Service Unavailable` with `X-SIE-Error-Code: PROVISIONING` and `Retry-After: 60`.
  2. Gateway increments pending demand metric.
  3. KEDA provisions a GPU node via cloud autoscaler (2–5 minutes).
  4. Container starts and pulls model weights from cluster cache bucket (`gs://` or `s3://`, 10–120 seconds).
  5. SDK clients configured with `wait_for_capacity=True` automatically back off and poll until capacity is ready.
  6. Cold-start budget: default `provision_timeout_s=420` (7 minutes).

### 5.3 SIE Relay & Cold-Start Masking
- For Serverless cloud endpoints, while dedicated GPU capacity boots from zero, requests for `generate` or `extract` can be transparently routed to partner inference backends.
- **Governance:** Embeddings and reranking are **never** relayed (always run on dedicated capacity).
- **Opt-out:** To enforce strict data residency, set `remote="forbid"` in the SDK or header `X-SIE-Remote: forbid`.
- **Response Headers:** `X-SIE-Served-By: local | remote`, `X-SIE-Upstream: sie-relay`, `X-SIE-Fallback-Reason: provisioning`.

---

## 6. Superlinked Blog & Intellectual Framework

Review of official Superlinked publications reveals key strategic arguments to leverage during judging:

1. **"Most AI tasks no longer need a frontier model" (Launch Post):**
   - 90% of subtasks in an enterprise AI system (classification, entity extraction, reranking, summarization, guardrailing) do not need 70B+ or frontier models.
   - Pushing small, domain-adapted models (0.5B to 8B) achieves 98% quality at 3% cost, with latency measured in milliseconds rather than seconds.
2. **"Most AI Document Demos Stop Before the Hard Part":**
   - Toy demos extract raw text and run naive chunking.
   - Production document intelligence requires structural verification: complex tables, multi-column reading order, handwritten notes, regional date formats, and negative financial balances.
3. **"When to Use a Workflow and When to Use an Agent":**
   - Naive hackathon projects build fully autonomous agent loops that loop indefinitely and fail unpredictably.
   - Winning systems build high-speed deterministic pipelines for predictable paths and invoke agent loops strictly as fallback supervisors when ambiguities or exceptions arise.
4. **"Fleet Management of Small Models":**
   - Single-model servers (like basic vLLM or Ollama instances) waste GPU memory or require separate machines per task.
   - SIE enables true multi-tenancy: running an embedder, reranker, zero-shot extractor, and small LLM on a single GPU using dynamic LRU eviction.

---

## 7. Console & Playground Intelligence

Analysis of `https://console.superlinked.com/console` confirms:
- **22 Task Tabs in Playground:** Semantic Search, Rerank, Sparse Embeddings, Multi-Vector, Image Search, Named Entities, Chat, Coding, Decide Yes/No, Classify, Knowledge Graph, Guardrails, Redact PII, Structured Output, Translation, Detect, Image Classify, Image Questions, Doc Fields, Speech to Text, OCR, Screenshot Mining.
- **Instant Multi-Language Code Export:** Every playground operation exports runnable snippets in Python (`sie_sdk`), TypeScript (`@superlinked/sie-sdk`), cURL, and Agent System Prompts.
- **Latency Telemetry on Every Response:**
  - `total_ms`: Total round-trip latency.
  - `queue_ms`: Time spent in JetStream worker queue.
  - `tokenization_ms`: Preprocessing and tokenization duration.
  - `inference_ms`: Raw GPU compute execution.
  - `postprocessing_ms`: Output shaping and vector normalization.

---

## 8. Cookbook Competitive Intelligence

Audit of `research/_sources/cookbook/` (46 recipes across 13 industries: `agentic`, `ecommerce`, `finance`, `healthcare`, `insurance`, `legal`, `manufacturing`, `personal`, `retail`, `security`, `sre`, `tools`, `why_sie`):
- **WhatsApp Group Intelligence:** Geek Room poll shows **0 out of 300+ participants** had touched the cookbook, despite the admin explicitly flagging it as "your holy grail for the win".
- **Superlinked's Built-in Mental Model:**
  - Recipes are built as deterministic pipelines (`recipe.py`) with optional Claude/LLM agent companions (`agent.py`) for exception handling.
  - 15 recipes run on a single local GPU image (`cuda12-default`).
  - 29 recipes require multi-image clusters or SIE Serverless.
  - Recipes in `agentic/` require an external orchestrator LLM (Anthropic Claude or local Ollama) using tool calling where SIE acts as the tool provider.

---

## 9. December 5 Handoff Protocol (Claude Code $\to$ Antigravity)

When the official problem statements drop on December 5, the user will initiate scaffolding with Claude Code. If/when Claude Code credits expire, the session transfers to Antigravity.

### Antigravity Handoff Audit Checklist
Upon resuming in this repository, execute the following audit in a single command before mutating code:
1. `git status && git log -n 5 --oneline` (ground current commit and modified files).
2. `git diff` (inspect uncommitted modifications).
3. `cd starter_kit && uv run pytest -q` (verify test baseline).
4. Inspect `research/pre_december_5/08_DECEMBER_5_ADAPTATION_PROTOCOL.md` and check off completed intake milestones.
5. Verify zero-spend compliance (`SIE_BUDGET_USD=0` by default; no unapproved Serverless API calls).
6. Proceed with implementation without conversational filler or apologies.
