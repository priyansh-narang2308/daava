# 11: Open Questions

## For the user (blocking Phase 3 paid experiments)
1. Please confirm in the Superlinked console: the promotional credit balance, that **no payment card** is attached, and that **no auto top-up** is enabled. (There is no balance API in `sie-sdk` 0.11.1.)
2. Provide `SIE_API_KEY` in `research/pre_december_5/experiments/.env`. It will never be printed, logged, or added to the zip.
3. Are 2–3 team members willing to record the 30 consented prompts (`experiments/data/speech/`)?
4. The `ANTHROPIC_API_KEY` in the shell environment returned **401 invalid x-api-key** (2026-11-19). Please provide a valid key in `starter_kit/.env` so the Claude planner can be verified live (expected smoke-test cost: cents).
5. Post the organizer questions in `13_ORGANIZER_QUESTIONS_MESSAGE.md` from a team account.

_Item 1–2 matter now only for Serverless-only models (Decide, Hy-MT2, GLM-OCR, Qwen3Guard): everything else runs on the self-hosted server for $0._

## For organizers (unchanged from `iteration_2/02` §E, still unanswered)
1. Is SIE use required in Track 1, and is there a minimum?
2. Are frontier LLM APIs allowed in both tracks? Are non-SIE models (ASR/OCR) allowed?
3. Are participant SIE credits available beyond the public $20?
4. What are the submission artefacts, the demo length, and is a deployed URL required?
5. Must teams pick a published statement, or may they propose their own within a track?
6. Is a WhatsApp integration welcome or neutral?
7. Can a team enter both tracks?
8. Is self-hosted `sie-server` acceptable as "using SIE", or must calls go through the hosted API? (added 2026-11-19; draft message in `13`)

## Technical (answered only by running the experiments)
| # | Question | Experiment |
|---|---|---|
| T1 | What is 1 credit in USD? Does `credits_debited` agree with the console? | PRE + console |
| T2 | Do embeddings fix cross-script retrieval (Devanagari ↔ Hinglish ↔ English)? | R1 |
| T3 | Which queries get *worse* after reranking? | R2 |
| T4 | Is Decide usable on Hinglish trade messages, and is its confidence informative? | X3/X3b |
| T5 | Does gliner2 add value beyond deterministic normalisation? | X4 |
| T6 | Does pii-redact know Aadhaar/PAN/GSTIN/UPI? | X6 |
| T7 | Whisper WER on real Hinglish voice notes; does it accept a language hint? | X1/X1b |
| T8 | Is Kapso's automatic transcript better or worse than Whisper for Hinglish? | K1 + X1 set |
| T9 | How is Hy-MT2 called (generate vs extract) on Serverless? | X2 |
| T10 | How long are cold starts with `remote="forbid"`? | logged ms in every run |
| T11 | Does Qwen3Guard catch business-logic injection? | X9 |

## Desk research still open (from iteration 2)
- Meta's official coexistence history-sync limits.
- DPDP Act 2023 / Rules obligations from a primary government source.
- Whether existing tools (AI Accountant, Tally; Semgrep, Nightfall) already cover the gaps behind prior candidates. Do this only if a brief points that way.
