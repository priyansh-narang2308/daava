# Generate & Tool Calling — Research

Sources (2026-11-17): `/docs/generate`, `/docs/generate/tool-calling`, `/docs/reference/api`, `/docs/engine/profiles`, release notes v0.11.x, `/models#chat`, cookbook `agentic/route_coding_tasks_to_open_models_first`.

## Surfaces [DOC]
| Surface | Use | Notes |
|---|---|---|
| `client.generate(model, prompt, max_new_tokens=…, temperature, top_p, stop)` | One-shot text | "Preview / early surface"; returns `text, finish_reason, usage, ttft_ms, tpot_ms` |
| `client.stream_generate(...)` | Streaming | chunks with `text_delta`, final `done` + usage |
| `POST /v1/chat/completions` (OpenAI SDK, base_url swap) | Chat, **tools**, `response_format` (JSON schema / grammar), streaming | Gateway; also on single server for dev |
| `POST /v1/messages` | Anthropic Messages clients | Added v0.11.0; no token counting |
| `/v1/responses`, `/v1/completions` | OpenAI compat | gateway only |

## Tool calling facts [DOC]
- Loop: send tools → model returns `tool_calls` (`finish_reason="tool_calls"`) → **you** run them → append `tool` messages → repeat. SIE never executes tools.
- ≤64 tools; names `^[a-zA-Z0-9_-]{1,64}$`; legacy `functions` rejected.
- `tool_choice`: auto/none/required/named; forced choice **cannot** combine with `response_format`; not available on Apple Silicon single node.
- **Arguments are not schema-validated** → validate yourself.
- Errors: `MODEL_OUTPUT_PARSE_ERROR` when `max_tokens` runs out mid-call; `parallel_tool_calls_violated`.
- Tool-capable models: `Qwen/Qwen3.5-4B` (8k ctx default; `:long-context` 32k), `Qwen/Qwen3.8-27B-FP8`, `zai-org/GLM-5.3-Flash` (91.6% tool calls right on 600 calls, $0.15/$0.50 per 1M), `google/gemma-4-31B-it` (Serverless gen route unavailable in cookbook tests), `meta-models/Muse-Glimmer-30B` (v0.11.1).

## Serverless prices observed on /models (2026-11-17)
| Model | In / Out per 1M tok | Notable measure |
|---|---|---|
| Qwen3.8-27B-FP8 | $0.25 / $2.75 | 98.9% rules kept under customer pushback (275 pushes), 0.74 s/reply |
| GLM-5.3-Flash | $0.15 / $0.50 | 91.6% tool calls correct |
| Gemma 4 31B | $0.45 / $1.50 | 94.3% exact field values on 546 docs |
| Qwen3.5-4B | $0.305 / $1.53 | MMLU-Pro 59.3% |
| DeepSeek V4.1 Flash | $0.30 / $1.20 | — |

## Where SIE Generate belongs vs a frontier LLM [INFER, grounded in cookbook evidence]
| Task | Best engine | Why |
|---|---|---|
| Multi-step planning with ambiguous, high-stakes branching | Frontier LLM (Claude via Anthropic API) | All 5 cookbook agents use Claude Opus 5.5 for the loop; event text says "frontier LLMs for planning and reasoning" |
| Bounded, verifiable sub-tasks (fix a lint, draft a templated reminder, translate, JSON from a page) | SIE Qwen3.8-27B / GLM-5.3-Flash | Cookbook coding router: open model finished 9/15 tasks; cost per run $0.22–0.25 vs Claude-only $0.57–0.61, same tests passed |
| Classification/routing/extraction | SIE extract models, **not** an LLM | 13 ms, $0.0035 per 1k messages vs LLM seconds and cents |
| Translation Hindi↔English | SIE Hy-MT2 / MADLAD | dedicated MT model |

**Pattern to show judges ("cascade")**: small SIE model first → verifier → escalate to frontier only on failure/low confidence; log cost + model per step. This is exactly the "Switch to SLMs" story on superlinked.com and makes SIE central rather than decorative.

## Risks
- Generation on Serverless can cold start for minutes (133–182 s measured for a large model on H100).
- Small-model tool loops drift; cap rounds (doc example caps at 5), temperature 0.
