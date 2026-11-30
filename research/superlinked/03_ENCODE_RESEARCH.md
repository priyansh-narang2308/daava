# Encode — Research

Sources (accessed 2026-11-17): `/docs/encode`, `/docs/encode/sparse`, `/docs/encode/multivector`, `/docs/encode/multimodal`, `/docs/encode/quantization`, `/docs/choosing`, `/docs/reference/sdk`, `/docs/reference/api`, `/docs/examples/benchmark`, `/models`. Local copies: `research/_sources/docs_pages/006,027–030,002,003,005,043.md`.

## SDK signature [DOC]
```python
client.encode(model, items, *, output_types=["dense"|"sparse"|"multivector"], is_query=False,
              instruction=None, output_dtype="float32"|"float16"|"int8"|"uint8"|"binary",
              options=None, gpu=None, wait_for_capacity=True, provision_timeout_s=None)
# Item: {id, text, images:[{data: bytes, format}], document, metadata, multivector}
# Result: {id, dense: np.ndarray, sparse: {indices, values}, multivector: [tokens, dim], timing}
```
HTTP: `POST /v1/encode/{model}` body `{"items":[{"text":…}], "params":{"output_types":[…],"output_dtype":…}}`. OpenAI-compatible: `POST /v1/embeddings`.

## Capability matrix

| Capability | What it does | Why an agent needs it | How (API) | Models | Limits | Hackathon use case |
|---|---|---|---|---|---|---|
| **Dense** | Fixed-length semantic vector | Memory recall, linking a message to the right invoice/ticket/runbook | `encode(m, Item(text))` | `Qwen/Qwen3-Embedding-4B` (Serverless, $0.06/1M tok, best catalog nDCG 0.602), `BAAI/bge-m3` (multilingual, 8192 ctx, $0.0377/1M), `intfloat/multilingual-e5-large` (self-host) | Asymmetric models need `is_query=True` for queries; fixed cosine thresholds break when you swap models (cookbook MODELS.md swap table) | Link a Hinglish voice-note transcript to the PO it refers to |
| **Instruction-tuned** | Embedding steered by a task instruction | Same text embedded differently for "find the dispute" vs "find the payment promise" | `instruction="Represent this message for retrieving …"` | Qwen3-Embedding, gte-Qwen2 | Instruction text must match training style | Different retrieval "lenses" per agent tool |
| **Sparse** | Token-weight vector (lexical) | Exact match on SKU codes, invoice numbers, GSTINs, error codes, stack-frame names | `output_types=["sparse"]` | `BAAI/bge-m3` (vocab 250k, multilingual), `naver/splade-v3`, `opensearch-neural-sparse` | Needs DB sparse support (Qdrant, Weaviate…); sparse never quantized below fp16 | Find "INV-2291" or `NullPointerException at OrderSvc.java:88` exactly |
| **Hybrid** | Dense + sparse in one call | Semantic + exact in one retrieval | `output_types=["dense","sparse"]` on bge-m3 | bge-m3 | Fusion weights are yours; benchmark showed RRF with BM25 *hurt* on 10-K data | Product names + meaning in Hinglish orders |
| **Multivector / ColBERT** | One vector per token, MaxSim scoring | Precise passage match in long docs (contracts, manuals, logs) | `output_types=["multivector"]`, `sie_sdk.scoring.maxsim(q, docs)` client-side | `jinaai/jina-colbert-v2` (8192 ctx, multilingual), `lightonai/GTE-ModernColBERT-v1` (Serverless), `answerai-colbert-small` | ~12× dense storage; queries padded to 32 MASK tokens | Find the exact clause "payment within 30 days of delivery" across agreements |
| **MUVERA** | Multivector → fixed-dim dense (20,480 for jina-colbert-v2) | Use ColBERT quality in plain HNSW DBs | model suffix `:muvera` | ColBERT family | Large vectors; some quality loss | Probably skip (complexity) |
| **Multimodal** | Text + image in same space | Search photos of goods/challans by text; image-to-image dedupe | `Item(images=[{"data":b,"format":"jpeg"}])` | `google/siglip-so400m-patch14-384` (Serverless, 1152d), CLIP family, `Qwen/Qwen3-VL-Embedding-2B` (also video) | Multiple images in one item are averaged | Match a photo of a damaged carton to the delivery |
| **Visual document** | Page image → multivector (no OCR) | Answer from scanned manuals/forms with tables & diagrams | `vidore/colpali-v1.3-hf`, `TomoroAI/tomoro-colqwen3-embed-4b:compact` (Serverless) | ColPali/ColQwen | Storage heavy | Search scanned rate cards / price lists |
| **Quantization** | int8/uint8 (4×), binary (32×), fp16 | Cheap storage, two-stage search | `output_dtype=` | any dense | Binary loses quality | Not needed at hackathon scale |
| **Batching** | Server batches by cost (len²) across concurrent requests | Throughput | pass a list of Items | — | — | Bulk-index chat history in one call |

## Measured quality reference [DOC /docs/examples/benchmark]
1,854 SEC 10-K queries, NDCG@10: BM25 0.185 → RRF(BM25+vector) 0.358 → bge-m3 dense 0.396 → bge-m3 multivector 0.435 → CE rerank alone 0.600 → **dual-multivector pool + cross-encoder rerank 0.621**. Lesson: *pool recall + reranking* matter more than picking the "best" embedder.

## Recommendations
- Track 1 (Hindi/Hinglish/English mixed): **`BAAI/bge-m3`** dense+sparse (multilingual, on Serverless, cheap) as default; `Qwen/Qwen3-Embedding-4B` as English-heavy alternative. **Test** on romanized Hinglish (e.g. "kal tak 40 peti bhej dena") — no published Indic numbers found.
- Track 2 (code, logs, tickets): `Qwen/Qwen3-Embedding-4B` dense + `bge-m3` sparse for identifiers.
- Do not use multivector/MUVERA unless retrieval quality is the demo's centrepiece.
- Vector store: in-memory numpy or Qdrant/LanceDB local; at hackathon scale (<100k items) numpy cosine is enough and removes a failure point.
