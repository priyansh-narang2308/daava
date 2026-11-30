# 03: SIE Capability Matrix

Evidence: **E** = executed by us · **D** = documented (catalogue/docs/SDK source) · **U** = untested. As of 2026-11-19, **no row has E for an SIE model.**

| Job | Model (Serverless) | Price (catalogue) | Evidence | What we know | What would change the verdict | Fallback if it fails |
|---|---|---|---|---|---|---|
| Dense retrieval, multilingual | BAAI/bge-m3 (dense+sparse+multivector) | not on saved page | D | One model gives dense+sparse; long context | R1 cross-script recall | Qwen3-Emb-4B; BM25 + translation |
| Dense retrieval | Qwen/Qwen3-Embedding-4B | $0.06/1M tok | D | Catalogue: 54.6% on 8 public sets | R1 | arctic-l-v2 |
| Dense retrieval | Snowflake/snowflake-arctic-embed-l-v2.0 | $0.0377/1M | D | Cheapest listed | R1 | — |
| Rerank | Qwen/Qwen3-Reranker-4B | $0.0425/1M; 55 ms/query listed | D | Catalogue: 91.2% right document first (499 q) | R2 worsened-query list | 0.6B; no rerank |
| Rerank (cheap) | Qwen/Qwen3-Reranker-0.6B | $0.017/1M | D | — | R2 | — |
| Classify (structured choice) | fastino/GLiNER2.5-Decide | $0.28/1M; 13.1 ms | D | Catalogue: 87.5% on 400 messages (English) | X3 Hinglish accuracy, X3b confidence gap | DeBERTa zero-shot; LLM |
| Classify (zero-shot NLI) | MoritzLaurer/deberta-v3-large-zeroshot-v2.0 | $0.129/1M | D | English NLI model | X3 | — |
| Field extraction | fastino/gliner2-large-v1 | $0.186/1M | D | JSON-schema `output_schema` (cookbook shape) | X4 hybrid gain, party F1 | Rules + LLM |
| PII redaction | superlinked/pii-redact | $0.08/1M; 61 ms | D | Catalogue: 90.9% masked (660 docs, SPIA); Indian IDs not stated | X6 span recall on Aadhaar/PAN/GSTIN/UPI | Regex + checksum (measured F1 0.959) + model for names |
| PII (labels) | urchade/gliner_multi_pii-v1 | $0.04/1M | D | Takes custom labels | X6 | — |
| ASR | openai/whisper-large-v3-turbo | $0.00276/audio-min | D | `Item(audio={"data","format"})`, segment timestamps | X1 WER on real Hinglish voice notes | Kapso auto-transcript (quality U) |
| Translation | tencent/Hy-MT2-1.8B | $3.15/1M chars | D | Call shape (generate vs extract) **unconfirmed** | X2 | LLM translation |
| OCR (photos) | zai-org/GLM-OCR | $0.25/1k photos | D | 71.0% on 372 photos (catalogue) | X7 on real photos (not yet) | LightOnOCR-3-4B ($2.05/1k pages) |
| Guardrail | Qwen/Qwen3Guard-Gen-4B | $24.39/1M checks | D | Targets harmful content | X9 on injection-shaped business chat | Deterministic allow-lists + LLM judge |
| Generate | Qwen/Qwen3.8-27B-FP8, GLM-5.3-Flash | listed | D | Fallback path, not perception | X10 | Frontier LLM (if allowed) |

## Platform facts (D, from SDK 0.11.1 source and docs)
- `credits_debited` on every metered response is the committed charge. `/v1/estimate` quotes a conservative ceiling without running the model.
- There is **no balance endpoint** in the SDK.
- Relay: extraction and generation may be served by a partner (`served_by: remote`) during cold starts unless `remote="forbid"`. Embedding and rerank are never relayed.
- Cold-start errors: `PROVISIONING` (503, Retry-After 60), `MODEL_LOADING`, `RESOURCE_EXHAUSTED`. The SDK has `wait_for_capacity` and `provision_timeout_s`.
- PyPI name is **`sie-sdk`** (import `sie_sdk`), not `superlinked-sdk`. It requires Python ≥ 3.12.
- Not on Serverless: `BAAI/bge-reranker-v2-m3` (self-host only).

## Deterministic components (E, measured)
| Job | Measured | Use it as |
|---|---|---|
| BM25 | NDCG@5 0.716 (36 docs) | First stage / hybrid partner; the baseline every model must beat |
| Number/date/ref normaliser | held-out F1 0.75–1.0 | Post-processor for any model's spans; verifier |
| Regex + checksum PII | F1 0.959; 1/18 false alarm | Mandatory layer for structured Indian IDs; model only adds names and context |
