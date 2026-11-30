# CLAUDE.md

## Infer-a-Thon 2026

### Context
- Event: Infer-a-Thon 2026 (Geek Room × Superlinked), virtual, teams of 1–4. Source: https://luma.com/f7ef30j2
- Tracks: **Track 1 "Agentic Businesses in India"**, **Track 2 "Agentic Engineering"** (frontier LLM for planning + Superlinked SIE for retrieval, reranking, classification, extraction, guardrails).
- **Official problem briefs, requirements, resources and evaluation criteria are released 2026-12-05.** Then a 7-day build.
- Mock APIs and sample datasets are allowed. "Build beyond basic LLM wrappers." Don't reproduce a cookbook project.

### Directory map
- `research/*.md`: iteration 1 (31 files). **Do not modify.**
- `research/iteration_2/`: requirements register, SIE/Kapso audits, competitors, 20 scored ideas, decision framework. **Do not modify.**
- `research/pre_december_5/`: Phase 3 readiness. Start with `00_CURRENT_READINESS_ASSESSMENT.md`. Measured evidence is in `02`/`03`; the Dec 5 procedure is `08`.
- `research/pre_december_5/experiments/`: baselines, SIE runner, fictional datasets, results JSON.
- `research/_sources/`: saved vendor docs (SIE docs dump, cookbook digest).
- `research/pre_december_5/drill/`: mock Dec 5 drill on a **fictional** brief (procedure rehearsal only; its shapes are not candidates). `score_official.py` is the Step 5 scorer.
- `research/pre_december_5/13_ORGANIZER_QUESTIONS_MESSAGE.md`: draft for the team to post. Claude does not send it.
- `starter_kit/`: **problem-agnostic** agent kit (Claude planner, SIE perception, verifiers, evals, approval gate, mocks, trace UI). `uv run pytest -q` runs offline. On Dec 5 read `starter_kit/PLUG_IN_THE_PS.md`. It is not a project; don't put candidate logic in `kit/`.
- `.sie-local/`: self-hosted `sie-server` venv + model cache (git/zip-excluded). Start with `./start_sie_local.sh`.

### When the briefs arrive (Dec 5)
Follow `research/pre_december_5/08_DECEMBER_5_ADAPTATION_PROTOCOL.md` step by step:
intake (`06`) → decomposition and traceability (`07`) → candidate-agnostic ideation → hard-constraint elimination → **official-rubric** scoring → judge simulation → decision + plan (`10`).
Work in `research/december_5/`. Don't start the app before `DECISION.md` exists.
Prior candidates (Milaan, PII Leak Plumber, etc.) are inputs only after the brief is decomposed. They are not defaults.

### Rules
- **Do not choose a project or a track before the official briefs are read.** No application code before the Dec 5 decision.
- **Never invent judging criteria or weights.** Use only official text. Quote it verbatim and mark our inferences `[ours]`.
- **Never fabricate results.** Every metric needs the script that produced it and the dataset size. Tiny fictional sets do not prove general validity; say so.
- Evidence levels: E = executed here, D = documentation only, U = untested. Reading docs never counts as validation.
- Cite a source URL for every material external claim. Add new sources to `12_SOURCE_REGISTER.md`.
- Use fictional test data only (`lib/indian_ids.py` generates checksum-valid fake Aadhaar/GSTIN). No real personal or business data. Real speech only from consenting team members (`experiments/data/speech/RECORDING_PROTOCOL.md`).
- Keep personal details of the user out of any request to external services.

### SIE (Superlinked Inference Engine)
- Python package **`sie-sdk`** (import `sie_sdk`, Python ≥ 3.12). There is no `superlinked-sdk`. Run with `uv run --python 3.12 --with sie-sdk==0.11.1 ...`.
- Client: `SIEClient(base_url="https://api.superlinked.com", api_key=..., timeout_s=..., remote="forbid"|None)`. Methods: `encode`, `score`, `extract`, `generate`, `list_models`, `estimate` (free cost quote).
- Spend: each response's `result["request"]["credits_debited"]` is the committed charge. **There is no balance API**, so balance, card and auto top-up can only be checked in the console. The credit→USD rate is not documented in the pages read.
- Use `remote="forbid"` for anything with personal data (Relay can route extract/generate to partners during cold starts).
- Verified vs unverified: see `research/pre_december_5/03_SIE_CAPABILITY_MATRIX.md` (local-run rows are labelled `backend=local`).
- **Self-hosting (free):** `./start_sie_local.sh` runs `sie-server` 0.11.1 on 127.0.0.1:8090 (Apple MPS). Experiments: `research/pre_december_5/experiments/run_local.sh <IDs>`. Not available locally: `GLiNER2.5-Decide`, `Hy-MT2`, `GLM-OCR`, `Qwen3Guard` (Serverless-only). The 4B models are skipped locally (disk/RAM).
- **Never run sie-server with its disk cache enabled against `~/.cache/huggingface`.** On 2026-11-19 its disk-pressure LRU eviction (threshold 85%) deleted 3 of the user's own HF models. The start script sets `SIE_DISK_CACHE_ENABLED=false` and a private cache under `.sie-local/hf-cache`; keep it that way.

### Zero-spend rule (user, 2026-11-19, overrides everything below)
- The user wants **$0 spent**: no Anthropic API, no SIE Serverless, no paid service of any kind. Use only local/free tools: Ollama for the planner (`KIT_PLANNER=local`, models `qwen3.5:2b`, `gemma4:e2b`, `gemma-4-e4b-it` already on disk) and self-hosted SIE on port 8090.
- Paid code paths stay off by default (`SIE_BUDGET_USD=0`, the `anthropic` package is an opt-in extra). Never enable them without the user explicitly asking.

### Credit rules (hard, only relevant if the user ever lifts the zero-spend rule)
- Use only confirmed promotional credits. Hard ceiling **$20**; experiment target ≈ $5 (`--budget-usd`, CLI refuses > 20).
- Before any paid call: the user confirms balance, no card, and no auto top-up; run `--dry-run` to estimate; record the estimate.
- Never purchase credits, never add a payment method, never run redundant experiments. Stop and ask if billing cannot be verified.
- Never print or log API keys. Keys live in `experiments/.env` (git-ignored, excluded from zips).

### Kapso (optional WhatsApp layer)
- Webhooks: HMAC-SHA256 of raw body in `X-Webhook-Signature`; dedupe `X-Idempotency-Key`; batches `{"batch":true,"data":[...]}`; retries immediately, +10 s, +40 s; media URL valid 5 min; audio arrives with `kapso.transcript`.
- Local mock harness verified 11/11 (`experiments/kapso_mock/`). Never connect a production number or send real business messages; use the sandbox or mocks.

### Implementation principles (after Dec 5)
- Local open-model planner (Ollama, free) + SIE perception models with clear jobs + **deterministic verifier** (checksums, number/date normalisation, arithmetic).
- Every SIE model must beat its deterministic baseline on a held-out set, or be removed (ablation).
- Report per-language metrics (English / Hinglish / Devanagari), cost per request, and latency, including cold starts.
- Keep a recorded demo fallback.
