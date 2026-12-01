# Risk and blocker register

Updated 2026-11-30. This register replaces the risk content of `docs/RISK_REGISTER.md`; that file is kept, and gets a banner via DAAVA-006.

## A. Decisions needed from the user or team (blockers)

| ID | Decision | Why it blocks | Options | Recommendation [ours] | Needed by |
|---|---|---|---|---|---|
| DECISION-01 | Zero spend vs the free $20 SIE Serverless promotional credits | Paid-only models (Qwen3Guard, GLM-OCR) and a fallback if local SIE fails | (a) strict $0, local only; (b) allow promo credits only, after confirming balance, no card, no auto top-up | (a). Revisit only if DAAVA-030 fails by end of Day 1. | End of Day 1 |
| DECISION-02 | **Resolved 2026-12-01 (`docs/implementation/decisions/GUARD_MODEL.md`).** Which guard model | REQ-11 needs "a guard model"; Qwen3Guard Serverless-only | `fastino/gliguard-LLMGuardrails-300M` locally on SIE + deterministic financial/promise/PII verifier | Selected & verified locally at $0 | Day 3 |
| DECISION-03 | **Resolved 2026-12-01: fictional brands, amounts derived from fixtures (DEMO_CASES_SPEC.md).** Canonical demo numbers and products | Fixtures, tests and the script all depend on them | ₹1,200 set vs ₹1,040 set; fictional brands | Fictional brands; amounts derived from fixtures | Mid Day 1 |
| DECISION-04 | **Resolved 2026-12-01 (`docs/implementation/decisions/UI_STACK.md`).** UI stack | Next.js costs build time | Single-file HTML via FastAPI vs Next.js | Single-file HTML (`apps/daava/frontend/src/index.html`) served by FastAPI | Day 1 |
| DECISION-05 | Update CLAUDE.md's Dec-5 gate (it requires `research/december_5/DECISION.md`; the briefs and decision already exist elsewhere) | Agents following CLAUDE.md will refuse to write app code | Edit CLAUDE.md, or create the expected DECISION.md pointing to `docs/PROJECT_DECISION.md` | User edits CLAUDE.md | Before DAAVA-001 |
| APPROVAL-A | Download `gliner2-large-v1` or `gliner_multi-v2.1` (Hugging Face, ~1–2 GB) | Extraction model not cached | approve / use regex + LLM only | Approve | Day 2 |
| APPROVAL-C | **Done 2026-11-30 (approved, downloaded, verified).** Re-download `Qwen/Qwen3-Reranker-0.6B` weights (~1.2 GB, Hugging Face); cached copy is an interrupted partial | Reranking/confidence (DAAVA-035) and DAAVA-030 acceptance | approve / skip reranker (BM25 + bge-m3 RRF only) | Approve, or skip if time is short (reranker is Should) | Day 2 |
| APPROVAL-D | **Done 2026-12-01 (approved, built, verified).** Local speech-to-text: pip `sie-server` lacked `sie-audio-prep` | Voice via local SIE Whisper (DAAVA-041) | Built from `research/_sources/sie/packages/sie_audio_prep` using `maturin==1.13.3` into `.sie-local` | Verified on `.wav` and Opus-in-Ogg (`served_by=local`, `$0`) | Day 4 |
| APPROVAL-B | **Done 2026-12-01 (approved, downloaded, verified).** Download `fastino/gliguard-LLMGuardrails-300M` into `.sie-local/hf-cache` | DECISION-02 local SIE guard model | approve / decline | Verified on local SIE (`served_by=local`, `$0`) | Day 3 |

## B. Risks

| ID | Risk | Likelihood | Impact | Evidence | Mitigation | Owner task |
|---|---|---|---|---|---|---|
| R1 | Local SIE cannot load or serve models | ~~High~~ **Low** (2026-11-30) | **Critical** (REQ-01) | 2026-11-19 all BLOCKED; 2026-11-30 encode (bge-m3), score (Qwen3-Reranker-0.6B) and extract (gliner PII) work locally; audio-prep missing | Offline mode with cached models, one model at a time, long timeouts; Day-1 smoke; escalate to DECISION-01 | 030 |
| R2 | No free guard model | ~~High~~ **Low** (2026-12-01) | Critical (REQ-11) | `fastino/gliguard-LLMGuardrails-300M` verified on local SIE (`0.059 s` warm, `$0`); deterministic checks always active | Two-stage fail-closed guard (`gliguard` + deterministic verifier); blocks on error/timeout | 036, 037 |
| R3 | Small local planner (2B) skips tools or plans badly | Medium | Medium | Kit note: 2B skipped optional tools in 1 run | Deterministic pipeline spine; verifiers; scripted fallback | 054–056 |
| R4 | Whisper load timeout / poor Hinglish WER | ~~Medium~~ **Low-Medium** (2026-12-01) | Medium (voice format) | Cold load 33.8 s / warm 6.2 s on `s01.wav`; synthetic `case2_gupta_hindi.ogg` transcribed `"पैंतीस पेटी"` as `"पैंटीस पेती"` | `resolve_voice` prefers local Whisper (`served_by=local`), falls back to Kapso transcript, asks on missing quantity | 041 |
| R5 | No SIE model beats its deterministic baseline | Medium | Medium | BM25 NDCG@5 0.716 on a different fictional task | Report honestly; keep SIE where no strong baseline exists (ASR, extraction) | 052, 073 |
| R6 | Accidental live WhatsApp send with real keys | Low | High | Live Kapso key in `.env` | Dry-run default, flag + allow-list + approval | 061 |
| R7 | Accidental paid SIE call | Low | High | Serverless URL is today's default | DAAVA-001 refuses Serverless at budget 0 | 001 |
| R8 | Overclaims in docs reach judges | Medium | High (credibility) | "Ready" statuses, invented baselines | Banners now; README numbers only from eval JSON | 006, 072, 076 |
| R9 | Tiny datasets give misleading metrics | High | Medium | n ≈ 40–60 messages planned | State n and caveat on every number; frozen test split | 021, 071 |
| R10 | Schedule: Day 1 is heavy (~35 h) | Medium | High | Effort estimate | Parallel streams; cut lines in roadmap | roadmap |
| R11 | Devanagari font / PDF generation issues | Low | Low | — | Bundle an OFL font; text-layer check | 017 |
| R12 | Real brand names in fixtures (e.g. "Maggi" in docs) | Medium | Low | PROJECT_DECISION/dossier | Fictional brands in all data | 007, 016 |
| R13 | `starter_kit` path dependency packaging friction | Medium | Low | — | PYTHONPATH fallback | 003 |
| R14 | Laptop resources: 22 GB cache, MPS memory with several models loaded | Medium | Medium | 4B models already skipped | Load only the models used; measure | 030, 074 |

## C. Closed or not-a-risk (verified)

- **Secret leak in git:** none found in tracked files or history (SECURITY_AUDIT §1).
- **Spend so far:** $0 (credits_debited_sum = 0 in every run log).
