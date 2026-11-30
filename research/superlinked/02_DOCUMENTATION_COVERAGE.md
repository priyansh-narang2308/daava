# SIE Documentation Coverage Register

Accessed 2026-11-17. Navigation tree = the 82 `/docs` URLs in `https://superlinked.com/sitemap-0.xml` (saved: `research/_sources/sitemap_urls.txt`). Content was read from the official full-text export `https://superlinked.com/llms-full.txt` (generated from the same source as the site, per `superlinked.com/llms.txt`), split into 82 pages at `research/_sources/docs_pages/NNN.md`. All 82 pages were accessible; none failed.

Status key: **Read** = read in full and understood. **Partial** = headings + key sections/code read. **Skimmed** = outline only (judged not relevant). **Test** = needs hands-on verification.

Non-doc marketing pages also read: `/serverless` (pricing/benchmark tables), `/models` (catalog, 150 models, 46 on Serverless), `/native-inference`, `/llms.txt`. Not read: 86 blog posts, 55 glossary pages, 30 news pages, 160 per-model pages (catalog summary used instead) — **gap**: individual model pages may hold per-language benchmarks.

| # | Page | Lines | Status | Key findings | Implementation relevance |
|---|---|---|---|---|---|
| 000 | What is SIE? | 83 | Read | Four primitives; LRU multi-model GPU sharing; open source | High |
| 001 | Quickstart | 258 | Read | Docker/Mac install; generate needs sglang image; Mac MLX on :8081 | High |
| 002 | Choosing a Model | 195 | Read | Multilingual: BGE-M3, multilingual-e5-large, Qwen3-Embedding-0.6B | High |
| 003 | Python SDK Reference | 957 | Read | encode/score/extract/generate signatures; output_schema; errors; pools; audio/video slots | High |
| 004 | TypeScript SDK Reference | 929 | Partial | Complete reference for the SIE TypeScript SDK. | Low (Python chosen) |
| 005 | HTTP API Reference | 712 | Read | Endpoint table incl. /v1/audio/transcriptions, /v1/rerank, /v1/chat/completions | High |
| 006 | How to generate embeddings with SIE | 297 | Read | is_query, instruction, output_types dense/sparse/multivector | High |
| 007 | How to rerank search results with SIE | 249 | Read | ScoreResult rank/score/item_id; 50–200 candidates | High |
| 008 | How to extract entities and structured data with SIE | 259 | Read | Item.text/images/document; GLiNER zero-shot; data field for schema/whisper/docling | High |
| 009 | How to generate text with SIE | 114 | Read | generate preview; stream_generate; max_new_tokens required | Medium |
| 010 | How to integrate SIE with your existing stack | 224 | Read | SIE connects to popular AI frameworks and vector databases through three integration paths: framework adapters | Medium |
| 011 | How to deploy SIE | 193 | Read | Run SIE as a single Docker server or as a Kubernetes cluster with gateway, config service, NATS, and GPU worke | Medium |
| 012 | Overview | 65 | Partial | End-to-end applications built with SIE. | Medium |
| 013 | Cold starts and SIE Relay | 236 | Read + Test | Relay only for gen+extract; 503 PROVISIONING; headers X-SIE-Served-By | High (cold starts) |
| 014 | Scale-from-Zero & Autoscaling | 280 | Partial | How KEDA autoscaling works, cold start expectations, and troubleshooting the provisioning (503) flow. | Low |
| 015 | Kubernetes in AWS | 292 | Skimmed | Deploy SIE on Amazon EKS with GPU autoscaling. | None |
| 016 | Kubernetes in Azure | 374 | Skimmed | Deploy SIE on Azure AKS with GPU autoscaling. | None |
| 017 | Kubernetes in GCP | 653 | Skimmed | Deploy SIE on Google Kubernetes Engine with GPU autoscaling. | None |
| 018 | Config GitOps Workflow | 159 | Skimmed | Push SIE model configs from a git repo via GitHub Actions, with idempotency keys and config-hash readiness ver | None |
| 019 | Docker | 316 | Partial | Run SIE in containers with GPU support. | Medium (fallback) |
| 020 | Monitoring & Observability | 454 | Partial | Health checks, OpenTelemetry metrics, collector-backed dashboards, and observability for SIE servers. | Low |
| 021 | Multi-GPU Serving | 167 | Skimmed | Split a generation model that does not fit on one GPU across several GPUs with tensor parallelism, on a single | None |
| 022 | Offline / Air-Gapped Deployment | 281 | Skimmed | Run SIE in clusters with no public internet access. Mirror weights and images to private storage. | None |
| 023 | Hardware & Capacity | 225 | Partial | GPU selection, memory planning, and capacity estimation for SIE deployments. | Low |
| 024 | Performance Tuning | 234 | Partial | Optimize SIE for your workload with batching, memory, and inference settings. | Low |
| 025 | Upgrade Runbook | 561 | Skimmed | Step-by-step guide for upgrading SIE clusters with pre-checks, rolling updates, and rollback procedures. | None |
| 026 | Usage and token counting | 356 | Read | usage tokens per primitive; credits metadata | Medium (cost proof) |
| 027 | Multi-modal | 333 | Read | Encode images and documents alongside text. | Medium |
| 028 | Multi-vector & ColBERT | 308 | Read | Per-token embeddings for late interaction retrieval. | Medium |
| 029 | Quantization | 356 | Read | Reduce vector storage with int8, uint8, and binary quantization. | Low |
| 030 | Sparse & Hybrid Search | 318 | Read | Use sparse embeddings for lexical matching and hybrid search. | Medium |
| 031 | Model Adapters | 176 | Partial | Thin wrappers that connect model families to the inference engine. | Low |
| 032 | Adding Models | 299 | Partial | Configure custom models for the SIE inference engine. | Low |
| 033 | Architecture | 192 | Read | gateway→NATS→sidecar→adapter; msgpack | High |
| 034 | Bundles | 181 | Partial | Dependency isolation for models with conflicting requirements. | Medium (bundles) |
| 035 | Config API | 490 | Read | append-only runtime model config | Low |
| 036 | LoRA Adapters | 177 | Partial | Declare compatible LoRA adapters in a model profile and select them per request. | Low |
| 037 | Model Profiles | 259 | Read | model:profile syntax; muvera/sparse profiles | Medium (profiles) |
| 038 | Gateway | 293 | Partial | Stateless Rust inference edge for multi-pod GPU clusters. | Low |
| 039 | Custom Evals | 186 | Partial | Evaluate models on your own labeled data: encode and rerank with the SDK, then score the rankings with NDCG an | High (evals) |
| 040 | Measurement Methodology | 395 | Partial | How the published Cloud benchmark numbers are measured: the quality reference and its 2% band, the fixed-rate  | Medium |
| 041 | Performance Evaluation | 109 | Partial | Measure latency and throughput against an SIE endpoint with response timing metadata, isolated resource pools, | Medium |
| 042 | Quality Evaluation | 92 | Partial | Measure retrieval quality against an SIE endpoint with NDCG@10, using the shipped retrieval-ablation benchmark | High |
| 043 | Find the best retrieval strategy for your RAG | 179 | Read | Dual-MV + CE rerank NDCG@10 0.621 vs dense 0.396 vs BM25 0.185 | High |
| 044 | Swap an OCR model with one identifier change | 108 | Partial | A multi-model OCR pipeline where the recognition VLM, the end-to-end document model, and the zero-shot NER are | Medium |
| 045 | Self-hosted product search in 5 min | 241 | Partial | Amazon-style search powered by three SDK calls: extract attributes, encode descriptions, score rerank candidat | Medium |
| 046 | Private fine-tuned compliance RAG | 164 | Partial | A regulatory RAG pipeline that hot-loads a domain LoRA at request time and reranks plus prunes context in one  | Low |
| 047 | Find SOTA embedding models by MTEB task | 494 | Skimmed | Semantic search across ~14K HF embedding models, ranked by task-specific MTEB scores. | Low |
| 048 | A Stripe Link checkout with an SIE fraud-risk gate | 227 | Partial | Three SIE primitives (extract, encode, score) score every order against a corpus of past fraud patterns before | Medium (gate pattern) |
| 049 | Build a multi-modal product classifier with embeddings | 427 | Partial | A structured evaluation of NLI, text retrieval, image retrieval, and cross-encoder reranking on Shopify's prod | Medium |
| 050 | Build a multimodal wine recommender with OCR | 163 | Partial | A demo that pairs preference-based retrieval and reranking with OCR-style label detection in one UI. | Low |
| 051 | OCR | 306 | Read + Test | 5 OCR models + Florence-2; docling profiles default/ocr | High (OCR) |
| 052 | Relations & Classification | 245 | Read + Test | GLiREL needs pre-extracted entities; GLiClass overflow_policy | High |
| 053 | Vision Tasks | 191 | Read | Florence-2 tasks; GroundingDINO bbox; Donut DocVQA | Medium |
| 054 | How to use tool calling with SIE | 660 | Read + Test | OpenAI tool loop; ≤64 tools; args NOT validated; Qwen3.5-4B 8k ctx (:long-context 32k) | High (tools) |
| 055 | Chroma | 323 | Partial | Use SIE embeddings with ChromaDB for vector search. | Low |
| 056 | CrewAI | 337 | Partial | Use SIE sparse embeddings in CrewAI hybrid search workflows. | Low |
| 057 | DSPy | 327 | Partial | Use SIE embeddings in DSPy programs for retrieval-augmented generation. | Low |
| 058 | Haystack | 576 | Partial | Use SIE embeddings, reranking, and extraction in Haystack RAG pipelines. | Low |
| 059 | LanceDB | 210 | Partial | Use SIE as the embedding, reranking, and extraction engine for LanceDB. | Low |
| 060 | LangChain | 770 | Partial | Use SIE embeddings and reranking in LangChain RAG pipelines. | Low |
| 061 | LlamaIndex | 691 | Partial | Use SIE embeddings and reranking in LlamaIndex RAG pipelines. | Low |
| 062 | Qdrant | 314 | Partial | Use SIE embeddings with Qdrant for vector search. | Medium (Qdrant) |
| 063 | Weaviate | 327 | Partial | Use SIE embeddings with Weaviate for vector search. | Low |
| 064 | Migrate to SIE | 58 | Partial | Switch from a managed embedding or decision API, or a single-model server, to SIE. Working before/after code p | Low |
| 065 | Cohere → SIE | 205 | Skimmed | Migrate Cohere embed-v3 and rerank-v3 to self-hosted SIE with catalog embedding models and bge-reranker-v2-m3. | None |
| 066 | Fastembed → SIE | 126 | Skimmed | Move from in-process Fastembed (ONNX) to out-of-process SIE serving. Same checkpoint, GPU-shared, multi-model. | None |
| 067 | Infinity → SIE | 139 | Skimmed | Migrate from michaelfeil/infinity single-model containers to SIE multi-model serving with managed deployment. | None |
| 068 | Modal → SIE | 153 | Skimmed | Consolidate sentence-transformers-on-Modal functions into one SIE deployment. Flat cost, no cold starts, multi | None |
| 069 | OpenAI → SIE | 254 | Partial | Migrate from OpenAI Embeddings to a self-hosted SIE cluster. Drop-in via the OpenAI-compatible endpoint, or us | Low |
| 070 | OpenAI Decisions → SIE | 192 | Read | /v1/decisions predicate/choice/score with GLiNER2.5-Decide | High (Decisions API) |
| 071 | TEI → SIE | 259 | Skimmed | Replace N single-model HuggingFace TEI containers with one SIE cluster. Same checkpoints, one process for dens | None |
| 072 | TypeSafe → SIE | 212 | Partial | Run TypeSafe System One code on SIE. Keep the TypeSafe SDK and your questions; change the base URL, the key an | Low |
| 073 | CLI Reference | 206 | Partial | Reference for the sie-server and sie-gateway command-line tools. | Low |
| 074 | Configuration | 278 | Partial | Environment variables for SIE server and cluster components. | Low |
| 075 | Release Notes | 1374 | Read | v0.11.1 (2026-11-12); typed-decision models; Cognee memory; Anthropic /v1/messages | High (current state) |
| 076 | Troubleshooting | 316 | Partial | Common issues and solutions for SIE server, SDK, and deployments. | Medium |
| 077 | Reranker Models | 96 | Read | Multilingual rerankers: bge-reranker-v2-m3, jina v2 | High |
| 078 | Multi-Vector Reranking | 110 | Partial | ColBERT MaxSim scoring for multi-vector reranking. | Medium |
| 079 | How SIE processes inference requests | 114 | Read | cost∝len² batching; timing breakdown | High |
| 080 | How to evaluate model quality and performance in SIE | 41 | Partial | quality vs performance separate; retrieval-ablation benchmark | High |
| 081 | Contributing | 156 | Skimmed | How to contribute to SIE - development setup, testing, and PR workflow. | None |

## Sitemap URL list (navigation tree)

- https://superlinked.com/docs
- https://superlinked.com/docs/choosing
- https://superlinked.com/docs/cloud/sie-relay
- https://superlinked.com/docs/deployment
- https://superlinked.com/docs/deployment/autoscaling
- https://superlinked.com/docs/deployment/cloud-aws
- https://superlinked.com/docs/deployment/cloud-azure
- https://superlinked.com/docs/deployment/cloud-gcp
- https://superlinked.com/docs/deployment/config-gitops
- https://superlinked.com/docs/deployment/docker
- https://superlinked.com/docs/deployment/monitoring
- https://superlinked.com/docs/deployment/multi-gpu
- https://superlinked.com/docs/deployment/offline
- https://superlinked.com/docs/deployment/resources
- https://superlinked.com/docs/deployment/tuning
- https://superlinked.com/docs/deployment/upgrades
- https://superlinked.com/docs/deployment/usage
- https://superlinked.com/docs/encode
- https://superlinked.com/docs/encode/multimodal
- https://superlinked.com/docs/encode/multivector
- https://superlinked.com/docs/encode/quantization
- https://superlinked.com/docs/encode/sparse
- https://superlinked.com/docs/engine
- https://superlinked.com/docs/engine/adapters
- https://superlinked.com/docs/engine/adding-models
- https://superlinked.com/docs/engine/architecture
- https://superlinked.com/docs/engine/bundles
- https://superlinked.com/docs/engine/config-api
- https://superlinked.com/docs/engine/lora
- https://superlinked.com/docs/engine/profiles
- https://superlinked.com/docs/engine/router
- https://superlinked.com/docs/evals
- https://superlinked.com/docs/evals/custom
- https://superlinked.com/docs/evals/methodology
- https://superlinked.com/docs/evals/performance
- https://superlinked.com/docs/evals/quality
- https://superlinked.com/docs/examples
- https://superlinked.com/docs/examples/benchmark
- https://superlinked.com/docs/examples/document-ocr
- https://superlinked.com/docs/examples/ecommerce-product-search
- https://superlinked.com/docs/examples/regulatory-intelligence-rag
- https://superlinked.com/docs/examples/semantic-hf-model-search
- https://superlinked.com/docs/examples/stripe-link-fraud
- https://superlinked.com/docs/examples/taxonomy-classification
- https://superlinked.com/docs/examples/wine-recommender
- https://superlinked.com/docs/extract
- https://superlinked.com/docs/extract/ocr
- https://superlinked.com/docs/extract/relations
- https://superlinked.com/docs/extract/vision
- https://superlinked.com/docs/generate
- https://superlinked.com/docs/generate/tool-calling
- https://superlinked.com/docs/integrations
- https://superlinked.com/docs/integrations/chroma
- https://superlinked.com/docs/integrations/crewai
- https://superlinked.com/docs/integrations/dspy
- https://superlinked.com/docs/integrations/haystack
- https://superlinked.com/docs/integrations/lancedb
- https://superlinked.com/docs/integrations/langchain
- https://superlinked.com/docs/integrations/llamaindex
- https://superlinked.com/docs/integrations/qdrant
- https://superlinked.com/docs/integrations/weaviate
- https://superlinked.com/docs/migrate
- https://superlinked.com/docs/migrate/cohere
- https://superlinked.com/docs/migrate/fastembed
- https://superlinked.com/docs/migrate/infinity
- https://superlinked.com/docs/migrate/modal
- https://superlinked.com/docs/migrate/openai
- https://superlinked.com/docs/migrate/openai-decisions
- https://superlinked.com/docs/migrate/tei
- https://superlinked.com/docs/migrate/typesafe
- https://superlinked.com/docs/quickstart
- https://superlinked.com/docs/reference/api
- https://superlinked.com/docs/reference/cli
- https://superlinked.com/docs/reference/configuration
- https://superlinked.com/docs/reference/contributing
- https://superlinked.com/docs/reference/release-notes
- https://superlinked.com/docs/reference/sdk
- https://superlinked.com/docs/reference/troubleshooting
- https://superlinked.com/docs/reference/typescript-sdk
- https://superlinked.com/docs/score
- https://superlinked.com/docs/score/models
- https://superlinked.com/docs/score/multivector

## Pages requiring hands-on testing before Dec 5

1. `/docs/extract` + Whisper/Granite Speech on **Hindi and Hinglish voice notes** (no Indic claims in configs).
2. GLiNER2 `output_schema` and GLiNER2.5-**multi**-Decide on romanized Hinglish chat text.
3. OCR (LightOnOCR-3-4B vs GLM-OCR) on a photographed handwritten/Devanagari delivery challan.
4. Tool calling with `Qwen/Qwen3.8-27B-FP8` on Serverless (cookbook confirms it works).
5. Cold-start times for every model in the demo path; Serverless free-credit amount.
