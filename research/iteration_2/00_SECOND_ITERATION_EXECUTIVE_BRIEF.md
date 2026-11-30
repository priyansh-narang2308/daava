# Iteration 2: Executive Brief

Prepared 2026-11-17. Research only: no product code (one disposable experiment script, not run). **No final project is declared**; the official briefs and criteria arrive Dec 5, 2026.

## What changed
1. **Original Hisaab doesn't survive.** Tagaada / OrderDak Collections (Surge Software) already advertises invoice import, Hindi/Hinglish reminders, AI reading of replies into promise/dispute/payment claim, TDS-aware bank matching, MSMED interest and Samadhaan packs, from free to ₹1,199/month. Its own pages also list what it does **not** do: voice notes, handwritten slips, AI reading of non-English replies (they go to a person), and a direct WhatsApp connection in OrderDak. (competitors/01)
2. **CI Failure Detective is no longer differentiated.** Nx Self-Healing CI, CircleCI Chunk, BuildPulse, Trunk and (per a secondary source) GitHub one-click CI auto-fix cover "log → fix → PR". (competitors/02)
3. **Model corrections:** `BAAI/bge-reranker-v2-m3` is **not on Serverless** (self-host only). There is no `GLiNER2.5-multi-Decide` in the catalogue. Gemma-4-31B is now priced on Serverless (this conflicts with the cookbook). SIE **Relay** may route extraction/generation to partners during cold starts unless `remote="forbid"`. (superlinked/01)
4. **Kapso cannot fetch past WhatsApp history** except through a one-time, opt-in coexistence sync whose limits aren't documented in what we read. It is a live transport, not a history source. (kapso/03)
5. The field is larger: **304 registrants** (was 202).

## Five strongest concepts (our weights; all within 5 points, so effectively tied)
| | Concept | Track | Score |
|---|---|---|---|
| 1 | **Milaan**: an agent that explains why our ledger and the counterparty's ledger disagree, with evidence, until both balances converge | 1 | 78.5 |
| 2 | **PII Leak Plumber**: runs the app with synthetic Indian PII, catches leaks in logs/traces/analytics with `superlinked/pii-redact`, fixes the source, proves zero leaks by re-run | 2 | 77.5 |
| 3= | Recipe/README Drift Sentinel | 2 | 75.5 |
| 3= | Retrieval Model Migration agent | 2 | 75.5 |
| 5 | Flake Fixer with statistical proof | 2 | 73.5 |
Just below (73.0): Sauda (Hisaab reframed as trade-agreement reconstruction; depends on Hinglish), Scheme-claim recovery, Bisect Hunter.

## Final decision-rule answers
- **Strongest Track 1:** Milaan. Sauda if the Hinglish tests pass and the brief centres on conversations.
- **Strongest Track 2:** PII Leak Plumber.
- **Hisaab:** dropped in its original form; its hard core lives on in Milaan/Sauda.
- **CI Failure Detective:** not differentiated; dropped as a main entry.
- **Best Kapso use:** Milaan's live loop (request → counterparty sends a statement photo over WhatsApp → agent re-plans). Not in Track 2.
- **Strongest SIE architecture:** perception models with clear jobs (OCR → gliner2 → Decide → bge-m3 + Qwen3-Reranker-4B; or pii-redact at the core) behind a deterministic verifier, with a frontier planner. Every model has to earn its place in the ablation (superlinked/04).
- **Most memorable demo:** PII Leak Plumber ("the app leaks Aadhaar numbers; one PR; re-run shows zero").
- **Ecosystem opportunity:** PII Leak Plumber as a cookbook `security/` recipe + OSS tool. Note: the cookbook forbids replay modes and eval sets inside recipes.
- **Biggest risks:** official briefs may not fit; zero user interviews; zero SIE measurements yet; competitor gaps for E6 unverified; Hinglish unknown; Track-1 frontier-LLM policy unknown.

## Needs your decision
1. **Authorize SIE spending** (the $20 free credit) to run X0–X10 (`superlinked/02`). Nothing has been measured yet.
2. **Run 3–5 interviews** (accountants/CAs; 2 backend engineers) before Dec 5 (`decision/03`).

## Folder map
`01` audit of iteration 1 · `02` requirements register · `superlinked/` deep dive, validation plan (+ script), architectures, ablation · `kapso/` docs audit, integration, limits · `competitors/` Tagaada/OrderDak, CI tools, differentiation · `ideation/` 20 ideas, top-10 scores (+ script), top-5 evidence, red team, demos · `ecosystem/` · `decision/` ranking, Dec 5 framework, experiments.
