# 00: Current Readiness Assessment

Prepared 2026-11-19. Problem briefs and evaluation criteria arrive **2026-12-05**. No project is chosen. No track is chosen. No application code exists.

## 1. Research status
| Area | State | Where |
|---|---|---|
| Event facts, tracks, constraints | Done; official text only up to the Luma page (re-checked 2026-11-17). WhatsApp group not read. | `iteration_2/02_HACKATHON_REQUIREMENTS_REGISTER.md` |
| SIE platform (models, prices, SDK, Relay, errors) | Done from docs + catalogue; **SDK installed and inspected 2026-11-19** (`sie-sdk` 0.11.1) | `iteration_2/superlinked/01`, this folder `03`, `12` |
| Kapso (webhooks, sandbox, limits, history) | Done from docs; **receiver logic exercised locally against documented payloads** (11/11 cases) | `iteration_2/kapso/*`, `05` |
| Competitors (Tagaada/OrderDak, CI tools) | Done (iteration 2) | `iteration_2/competitors/*` |
| Ideas | 20 scored in iteration 2; **deliberately frozen.** No new ideas in this phase. | `iteration_2/ideation/*` |
| User interviews | **Not done** (0 interviews) | `iteration_2/decision/03` |
| Official evaluation criteria | **Unknown until Dec 5** | — |

## 2. Capability evidence levels
Labels: **E** = verified by execution in this repo · **D** = documentation only · **U** = untested.

| Capability | Level | Evidence |
|---|---|---|
| BM25 / exact-match retrieval on our 36-doc mixed-language corpus | E | `experiments/results/baseline_retrieval.json`: BM25 NDCG@5 0.716, Recall@5 0.678; Devanagari queries Recall@5 0.292 |
| Rule extraction of amounts/dates/refs/qty (incl. hazaar/lakh, Devanagari digits, relative days) | E | dev (rules written on it) F1 0.78–1.0; **held-out** F1 0.75–1.0 |
| Rule-based message-type classification | E (weak) | dev 0.95 (overfit), **held-out 0.375** |
| Regex + checksum Indian PII detection (Aadhaar Verhoeff, GSTIN mod-36, PAN, UPI, keys, tokens) | E | F1 0.959, 1/18 negative lines falsely flagged; cannot find person names (0/2) |
| Kapso webhook receiver logic (HMAC, idempotency, batch, retry, audio transcript field, history_sync origin) | E (local mock only) | `results/kapso_mock_results.json` |
| SIE runner: budget cap, dry-run cost, BLOCKED path, key redaction | E (no-key + dry-run paths only) | `results/run_summary_*`; dry run = 353 calls, catalogue est. $0.033 |
| SIE embeddings (bge-m3, Qwen3-Emb-4B, arctic-l-v2) beat BM25 on our data | U | runner R1 ready; BLOCKED: no key |
| SIE rerank (Qwen3-Reranker-4B / 0.6B) improves top-5 | U | R2 ready; BLOCKED |
| GLiNER2.5-Decide / DeBERTa zero-shot on Hinglish message types | U | X3 ready; BLOCKED |
| gliner2 structured extraction on Hinglish | U | X4 ready; BLOCKED |
| `superlinked/pii-redact` on Indian identifiers | U | X6 ready; BLOCKED |
| Whisper turbo on real Hinglish voice notes | U | X1 needs consenting team recordings (none yet) + key |
| Kapso auto-transcript quality for Hinglish | U | field documented; quality unknown |
| OCR on phone photos / handwriting | U | only a clean synthetic invoice exists (X7) |
| Qwen3Guard on business-logic prompt injection | U | X9 ready; BLOCKED |
| Credit → USD conversion of `credits_debited` | D-gap | **not documented** in pages read; PRE tries to derive it from `/v1/estimate` |
| Account balance / auto top-up / card status | **Cannot be checked from code** | no balance API in SDK 0.11.1 or docs; console only |

## 3. External dependencies
| Dependency | Needed for | Status |
|---|---|---|
| `SIE_API_KEY` + console confirmation of promo balance, no card, no auto top-up | All SIE experiments | **Waiting on user** |
| 2–3 consenting team speakers | X1/X1b | Waiting; protocol ready (`experiments/data/speech/RECORDING_PROTOCOL.md`) |
| Kapso account + sandbox (optional) | Live round-trip K1 | Not started; optional |
| Organizer answers (7 questions) | Track rules, LLM use, credits | Not asked yet (`iteration_2/02` §E) |
| Python ≥ 3.12 for `sie-sdk` | Runner | Available via `uv` (verified) |

## 4. Not needed before the briefs arrive
- Product code, UI, database schema, deployment.
- Choosing between Milaan / PII Leak Plumber / others. The briefs may make all of them irrelevant.
- More ideation, more competitor teardowns, pitch decks.
- Kapso production number, templates, or business verification.
- Spending SIE credits on generate/LLM models (X10 is opt-in only).

## 5. Readiness verdict
- **Process readiness: high.** Intake → decomposition → elimination → scoring → plan are written (`06`–`10`) and can be run by a fresh Claude Code session from `CLAUDE.md`.
- **Technical readiness: partial.** Deterministic baselines are measured. **No SIE model has been called yet,** so every SIE capability claim stays at D or U until the runner is executed with a key.
- **Biggest single unblocker:** run `PRE R1 R2 X3 X4 X6 X1S X7 X9` (est. well under $0.10 at catalogue prices; capped at $5).

## Update 2026-11-19 (afternoon): self-hosting, starter kit, drill
| Area | Status | Evidence |
|---|---|---|
| SIE billing blocker | **Bypassed for most models** with self-hosted `sie-server` 0.11.1 (MPS) | `start_sie_local.sh`, `.sie-local/logs/server.log` |
| Local SIE experiments | **Pending model downloads** (about 1 MB/s; essentials ≈ 6 GB). No local SIE result exists yet. | `experiments/run_local.sh` |
| Serverless-only models | Decide, Hy-MT2, GLM-OCR, Qwen3Guard still need a key and confirmed credits | `11` Q1–2 |
| Starter kit | Built, 27/27 offline tests pass (E for wiring and deterministic parts only) | `starter_kit/`, `uv run pytest -q` |
| Claude planner live | **Not verified**: env key returned 401 | `starter_kit/README.md` |
| Demo UI | Rendered and exercised offline (scripted planner, fake SIE) | browser check, 2026-11-19 |
| Dec 5 procedure | Drilled on a fictional brief; 5 friction points fixed (new `score_official.py`, kit cluster + approval gate) | `drill/DRILL_REPORT.md` |
| Organizer questions | Drafted, not sent | `13_ORGANIZER_QUESTIONS_MESSAGE.md` |
| Incident | sie-server's disk-pressure eviction deleted 3 user HF models (Systran/faster-whisper-base.en, Systran/faster-whisper-small.en, hexgrad/Kokoro-82M). Fixed config; models are re-downloadable. | `CLAUDE.md` SIE section |
