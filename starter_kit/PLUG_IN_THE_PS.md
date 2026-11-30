# Plugging the official problem statement into the kit

Do this only **after** `research/december_5/DECISION.md` exists (protocol `08`, Step 7).

## Hour 0–2: skeleton
1. Copy `examples/kb_agent.py` to `examples/<project>.py`. Keep the shape: `SYSTEM`, `build_tools()`, `VERIFIERS`, `make_agent()`.
2. Write `SYSTEM` from the PS's own words: the user, the job, the refusal rules. Leave out tool-usage essays; tool descriptions carry that.
3. Each PS requirement row (`07_REQUIREMENT_TRACEABILITY_TEMPLATE.md`) maps to one of:
   - **a tool** (it does something, or fetches data or mocks): `@reg.tool`
   - **a perception job** (it reads messy input): call `P.embed/rerank/classify/extract/pii/transcribe` inside a tool
   - **a verifier** (it must always hold): `fn(trace) -> (ok, msg)`
4. Mock every external system with `MockAPI` and give it a fail rate, so the demo shows recovery.
5. Point `app/server.py`'s `AGENT_FACTORY` at the new `make_agent`. The UI needs no change.

## Day 1–2: evaluation before polish
1. Build `evals/<task>.jsonl` (`id`, `input`, `expected`, `lang`) from fictional data, held out from anything used to tune prompts or rules.
2. Make the baseline a deterministic or rules-only variant (`kit/india.py`, BM25). Every SIE model has to beat it in `ablation()`, or it gets removed (CLAUDE.md rule).
3. Paste the `to_markdown()` table into the README and the pitch. It must include n, per-language results, p50/p95 and $/item.

## Choosing perception models (from Phase 3 evidence; see `research/pre_december_5/03`)
| Need | Default | Swap via |
|---|---|---|
| Multilingual / cross-script search | `BAAI/bge-m3` + BM25 (RRF) | `MODELS["embed"]` |
| Re-ordering top-20 | `Qwen/Qwen3-Reranker-0.6B` | `MODELS["rerank"]` |
| Routing / intent | deberta zero-shot (local, $0). `GLiNER2.5-Decide` is Serverless-only and paid, so off | `MODELS["classify"]` |
| Field extraction | `gliner2-large-v1` → then `india.parse_amount/resolve_date` | `MODELS["extract"]` |
| PII | `india.find_pii` (checksums, $0, measured F1 0.959 on 48 fictional lines). `superlinked/pii-redact` could not be downloaded (HF 401); `urchade/gliner_multi_pii-v1` is the local alternative to test | `MODELS["pii"]` |
| Voice | `whisper-large-v3-turbo`, or Kapso's transcript | `MODELS["asr"]` |

## Switches
- `KIT_PLANNER=scripted`: no-network demo fallback. Record a run with it as the backup video.
- `KIT_PERCEPTION=fake`: lets the UI and tests run with no SIE.
- `KIT_LOCAL_MODEL=qwen3.5:2b|gemma4:e2b|gemma-4-e4b-it`: bigger is slower but plans better. Pick with evals, not by feel. `KIT_LOCAL_THINK=1` turns on reasoning (slower).
- **Zero spend:** never set `KIT_PLANNER=claude` or an SIE Serverless key. Every default is free and local.

## Don'ts
- Don't add a vector DB, queue or framework unless the PS needs one. In-memory is enough for a demo.
- Don't let the LLM do arithmetic, checksums or date maths. Make those tools and verifiers.
- Don't present `FAKE:` model rows, synthetic TTS audio or tiny-set numbers as general validity.
