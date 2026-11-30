# Extract — Research

Sources (2026-11-17): `/docs/extract`, `/docs/extract/ocr`, `/docs/extract/relations`, `/docs/extract/vision`, `/docs/migrate/openai-decisions`, `/docs/migrate/typesafe`, `/docs/reference/sdk`, release notes v0.10–v0.11.1, `/models`, cookbook code (`personal/turn_messages_into_actions/recipe.py`, `agentic/*/sie_calls.py`), model YAMLs in `sie/packages/sie_server/models`.

`extract` is SIE's most important primitive for agents: it turns audio, images, PDFs and messy text into typed data with confidence scores.

## API [DOC]
```python
client.extract(model, items, *, labels=None, output_schema=None, instruction=None,
               options=None, gpu=None, wait_for_capacity=True, provision_timeout_s=None)
# Item inputs: text | images=[bytes or {data,format}] | document={data,format} | audio={data,format}
# Result fields: entities[{text,label,score,start,end}] | relations[{head,tail,relation,score}]
#                | classifications[{label,score}] | objects[{label,score,bbox}] | data{...}
```
`data` holds docling output, GLiNER2 `output_schema` results, typed decisions, and speech transcripts (`data.text`, `data.segments`). [DOC; cookbook code]

## Sub-capabilities

| Capability | Model(s) on Serverless | Input → Output | Notes / limits | Agent use |
|---|---|---|---|---|
| **Zero-shot NER** | `numind/NuNER_Zero` ($0.05/1M), `urchade/gliner_multi-v2.1` (multilingual, self-host), `gliner2-large-v1` | text + `labels` → spans with score, offsets | Labels at query time; offsets enable highlighting/verification | Pull party, item, qty, rate, date from a chat line |
| **Schema extraction (GLiNER2)** | `fastino/gliner2-large-v1` ($0.186/1M), `gliner2-base-v1` | text + JSON `output_schema` `{"type":"object","properties":{field:{type,description}}}` → `data{field: value}` | ~512-token window → window long text; values may be hallucinated → cookbook checks each value is a substring of the window; Serverless returns HTTP 500 when nothing found | Typed order/promise/dispute records |
| **Typed decisions** | `fastino/GLiNER2.5-Decide` ($0.28/1M, 13.1 ms), `GLiNER2.5-multi-Decide` (mDeBERTa, 2048 tok, multilingual; *Serverless status unverified*), `MoritzLaurer/deberta-v3-large-zeroshot-v2.0` (90.7% on Typed Decisions), `vllm-sr/d3-ultra` | text + `output_schema={qid:{"type":"choice","instructions":…, "criteria":{label: description}}}` → `data[qid].probabilities` ; also predicate (yes/no) and score (ordinal levels). Also via OpenAI-compatible `POST /v1/decisions` | Probabilities let you **abstain** (cookbook: min score 0.50, min margin 0.15) | Router: "is this a payment promise / dispute / new order / price negotiation?"; "does the customer threaten to stop buying?" |
| **Classification** | `knowledgator/gliclass-*`, DeBERTa zero-shot | text + labels → classifications | GLiClass 512 tok with `overflow_policy` (`truncate_text`/`error`) | Coarse intent tagging |
| **Relations** | `knowledgator/gliner-relex-large-v1.0` ($0.22/1M; FewRel score 110 vs Claude Sonnet 5.5 = 100 on Superlinked's test), `jackboyla/glirel-large-v0` (needs entities in `metadata`) | text → (head, relation, tail, score) | | Build a relationship graph: `Sharma Traders --owes--> ₹48,000`, `invoice --disputed_by--> message` |
| **PII redaction** | `superlinked/pii-redact` (composite GLiNER-PII + NuNER, 90.9% masked, 61 ms/doc), `gliner_multi_pii-v1`, `gliner2-privacy-filter-PII-multi` | text → PII spans | Run **before** sending text to a frontier LLM (all 5 cookbook agents do this) | Mask phone numbers/names/UPI IDs from chats |
| **Guardrails** | `Qwen/Qwen3Guard-Gen-4B` (chat endpoint), `fastino/gliguard-LLMGuardrails-300M`, `granite-guardian-3.0-2b` | prompt → safety verdict | Qwen3Guard answers "Safety: …" text | Prompt-injection screen on inbound WhatsApp text and repo issues |
| **OCR → Markdown** | `lightonai/LightOnOCR-3-4B` (73.2% olmOCR-style checks, $2.05/1k pages), `zai-org/GLM-OCR` ($0.25/1k photos), `LightOnOCR-2-1B`, `docling` (born-digital PDF/DOCX, profile `ocr` for scans), `PaddleOCR-VL-1.5` (109 languages; self-host), `xiaomi-research/Xiaomi-OCR-0` | image or PDF → Markdown (`entities[0].text` or label `markdown`) | GLM-OCR table layout broke cookbook parsers; LightOnOCR-2 found no MRZ fields; **Devanagari/handwriting untested** | Read photographed challans, bills, GST invoices, cheques |
| **Vision** | `facebook/sam3`, `IDEA-Research/grounding-dino-base`, `owlv2`, Florence-2 (caption, OD, DocVQA), Donut (CORD receipts, DocVQA) | image (+labels/question) → boxes/captions/answers | | Count cartons in a delivery photo; detect damage |
| **Speech-to-text** | `openai/whisper-large-v3-turbo` ($0.00276/min; multilingual, also `/v1/audio/transcriptions`), `nvidia/parakeet-tdt-0.6b-v3` ($0.00075/min; **25 European languages only** per release notes), `ibm-granite/granite-speech-5.0-2b` (v0.11.0; languages not stated) | `Item(audio={"data":bytes,"format":"ogg"})` → `data.text`, `data.segments` | **For Hindi/Hinglish use Whisper; Parakeet is unsuitable.** No Indic WER published by Superlinked. Sarvam Saaras V3 (external, not SIE) claims Hinglish strength — out of scope unless rules allow non-SIE ASR | Transcribe WhatsApp voice notes (`.ogg/opus`) |
| **Translation** (via `generate`) | `tencent/Hy-MT2-1.8B` (chrF++ 48.1), `google/madlad400-3b-mt` (400+ langs, 512 ctx) | text → text | Generation route, not extract | Normalize Hindi → English before extraction |

## Confidence handling pattern (cookbook-proven)
1. Window text to the model's context; merge per-window probabilities by **max then renormalize** (`merge_probabilities` in turn_messages_into_actions).
2. Abstain → question to human when top < 0.50 or margin < 0.15 (thresholds in `rules.yaml`).
3. Verify every extracted string is literally present in source (`in_text()`), drop otherwise.
4. Two windows disagreeing on a single-valued field (amount, date) ⇒ question, never "first wins".

This is the core of "agent reliability" and is reusable for any idea.

## What extraction gives an agent
It converts *unstructured evidence* into *typed, scored, source-anchored facts*. The frontier LLM then reasons over facts instead of raw media; Python can check arithmetic and rules over facts. That makes SIE's role structural, not cosmetic — the key argument to judges.
