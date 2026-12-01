Workflow: Indian FMCG distributor accounts teams reconcile brand scheme circulars against ERP billing CSVs and messy salesman WhatsApp text, voice notes, and challans to recover earned trade-promotion payouts without missing deadlines or leaking duplicate claims.
Input: Synthetic brand scheme rules, distributor ERP billing CSVs, Hinglish and Devanagari WhatsApp messages, Ogg/Opus voice notes (`openai/whisper-large-v3-turbo`), and delivery challan or invoice references.
Action: Extracts entities, matches colloquial Hindi/Hinglish descriptions to canonical SKUs with calibrated abstention (`NEEDS_CLARIFICATION`), computes deterministic slab payouts with partial-bill holds (`ON_HOLD`) and duplicate blocking, drafts guard-checked replies (`fastino/gliguard-LLMGuardrails-300M`), and routes high-value claims to human approval (`APR-xxxx`).
Proof: Offline pytest and secret-scan suites in `apps/daava` and `starter_kit` (`./scripts/check.sh`), live local SIE 5-case vertical slice (`evals/results/vertical_slice_20261201_131023.json`), and split retrieval/abstention ablations (`evals/results/calibration_dev_20261201_181624.json`, `evals/results/matching_ablation_test_20261201_030409.json`, `evals/results/matching_ablation_holdout2_20261201_030857.json`, `evals/results/matching_ablation_holdout3_20261201_113119.json`, `evals/results/matching_ablation_holdout4_20261201_182213.json`).

# Daava: Distributor Trade-Entitlement Recovery Agent

Distributor-side agent for Indian FMCG distributors (Track 1, Infer-a-Thon 2026). All company, scheme, invoice, and audio fixtures in this repo are synthetic (`Kurkuri Foods` / `Narmada Trade Links`, scheme `SCH-KF-2026-11`).

## Quickstart (Zero Spend, Local SIE)

1. Start local SIE inference on `127.0.0.1:8090` (caches only in `.sie-local/hf-cache`, offline Hub mode enabled by default):

```bash
./start_sie_local.sh
```

2. Run offline verification (test suite + secret scan):

```bash
./scripts/check.sh
```

3. Run live local SIE smoke, 5-case end-to-end vertical slice, or open the interactive approval console (`http://127.0.0.1:8000`):

```bash
cd apps/daava
uv run pytest -m live_local -q
uv run python scripts/demo_vertical_slice.py
cd ../..
PYTHONPATH=.:starter_kit SIE_BASE_URL=http://127.0.0.1:8090 uv run --project apps/daava uvicorn apps.daava.backend.api.app:create_app --factory --port 8000
```

## Architecture & Pipeline

- **Webhook worker queue & API (`backend/api/app.py`, `backend/api/webhooks.py`) + Approval Console (`frontend/src/index.html`):** HMAC-SHA256 Kapso webhook ingestion (`POST /webhooks/kapso`) with replay-window/idempotency deduplication and background worker queue (`async_webhooks=True` default in `create_app()`, returning `202` + `GET /jobs/{job_id}`), single-file claims inbox, evidence/dossier viewer, 1-click approve/reject (`POST /claims/{id}/approve`, `POST /claims/{id}/reject`), PII-redacted execution trace export (`GET /claims/{id}/trace`), tamper-evident SQLite audit chain (`GET /audit`), and `DAAVA_ENV=development` demo replay controls.
- **Voice Ingestion (`backend/ingestion/voice.py`):** Transcribes WhatsApp voice notes via `SIE.transcribe()` (`openai/whisper-large-v3-turbo` over `sie_audio_prep`).
- **Entity Extraction (`backend/sie/client.py`):** Multilingual entity extraction with `urchade/gliner_multi_pii-v1`.
- **Cross-Script SKU Matcher (`backend/matching/`):** `BAAI/bge-m3` cosine similarity calibrated on `dev` (`n=25`) plus deterministic pack-size/size-adjective cues across same-stem two-pack families and explicit abstention when confidence or margin falls below threshold (`Qwen/Qwen3-Reranker-0.6B` benchmarked and retired from default pipeline; see [RERANKER_DECISION.md](../../docs/implementation/decisions/RERANKER_DECISION.md)).
- **Deterministic Entitlement & Approval Engine (`backend/domain/`):** Exact slab calculation (`Decimal`), partial-bill withholding (`ON_HOLD`), idempotent duplicate blocking, and approval gates (`APR-xxxx`).
- **Fail-Closed Outbound Guard (`backend/messaging/guard.py`):** Two-stage check requiring both `fastino/gliguard-LLMGuardrails-300M` returning exact `"safe"` (model errors/timeouts return `GuardLabel.ERROR` and block) and deterministic verification of amounts, quantities, and PII before queuing in `DryRunOutbox`.

## Verified Local Models (`$0`, `served_by=local`)

| Role | Model ID | Cold / Warm Latency | Measured Result File |
|---|---|---|---|
| Embeddings | `BAAI/bge-m3` | `18.34s` / `0.044s` | [sie_smoke_20261130-222712.json](evals/results/sie_smoke_20261130-222712.json) |
| Reranker | `Qwen/Qwen3-Reranker-0.6B` | `11.67s` / `0.184s` | [sie_smoke_20261130-230856.json](evals/results/sie_smoke_20261130-230856.json) |
| Entity Extraction | `urchade/gliner_multi_pii-v1` | `9.5s` / `0.197s` | [sie_smoke_20261130-222731.json](evals/results/sie_smoke_20261130-222731.json) |
| Speech Transcription | `openai/whisper-large-v3-turbo` | `33.83s` / `6.247s` | [sie_smoke_20261201-115357.json](evals/results/sie_smoke_20261201-115357.json) |
| Outbound Safety Guard | `fastino/gliguard-LLMGuardrails-300M` | `11.19s` / `0.059s` | [sie_smoke_20261201-130607.json](evals/results/sie_smoke_20261201-130607.json) |

## Measured Benchmark & Vertical Slice Results

- **5-case live local slice ([vertical_slice_20261201_131023.json](evals/results/vertical_slice_20261201_131023.json)):** `21.2s` total (`index_build_ms=914.9`), all 5 synthetic cases plus retry deduplication pass (`ON_HOLD` `held=1000.00` on missing bill, `PENDING_APPROVAL` `amount=45000.00` -> `APPROVED` `APR-0001`, 6 `gliguard` checks `served_by=local`).
- **SKU matching & abstention splits (see [MATCHING_ABLATION.md](../../docs/evals/MATCHING_ABLATION.md)):**
  - `dev` (`n=25`, [calibration_dev_20261201_181624.json](evals/results/calibration_dev_20261201_181624.json)): `16/16` answerable matched (`0` wrong, `abstain_recall=1.0`, chosen `min_sim=0.78`, `margin=0.145`).
  - `test` (`n=29`, [matching_ablation_test_20261201_030409.json](evals/results/matching_ablation_test_20261201_030409.json)): `20/23` answerable matched, `0` wrong, p50 `357ms` (exact match: `20/23`).
  - `holdout2` (`n=39`, [matching_ablation_holdout2_20261201_030857.json](evals/results/matching_ablation_holdout2_20261201_030857.json)): `7/23` matched (`6` wrong from a family-alias bug; fixed post-hoc -> `5/23`, `0` wrong).
  - `holdout3` (`n=39`, scored once post-fix, [matching_ablation_holdout3_20261201_113119.json](evals/results/matching_ablation_holdout3_20261201_113119.json)): exact `0/23` (`0` wrong), BM25 `5/23` (`2` wrong), `bge-m3` `5/23` (`0` wrong), `+reranker` `5/23` (`0` wrong), abstain recall `1.0` (`22%` blind coverage).
  - `holdout4` (`n=37`, scored once after size-word cue, [matching_ablation_holdout4_20261201_182213.json](evals/results/matching_ablation_holdout4_20261201_182213.json)): exact `3/20` (`0` wrong), BM25 `15/20` (`0` wrong), `bge-m3` **`15/20` (`75%` coverage, `0` wrong, `1.0` abstain recall, p50 `303.4ms`)**, `+reranker` `15/20` (`0` wrong, p50 `531.7ms` / p95 `9142.3ms`).

<a id="what-already-exists"></a>
## What Already Exists

Closest existing product: **VipraTech Claim Recovery for Distributors** ([https://vipratech.in/use-cases/distributor-claim-recovery/](https://vipratech.in/use-cases/distributor-claim-recovery/), accessed 2026-12-01), alongside brand-side Trade Promotion Management and DMS tools including VipraTech Scheme Claims Settlement, Bizom TPM, BeatRoute DMS, and FieldAssist FAi DMS Agent. Full comparison and verified URLs are in [COMPETITOR_STATEMENT.md](../../docs/implementation/COMPETITOR_STATEMENT.md) and [12_SOURCE_REGISTER.md](../../research/pre_december_5/12_SOURCE_REGISTER.md).

VipraTech already targets distributor-side tracking of raised claims across principals, Tally exports, and credit-note reconciliation. Daava specifically addresses messy pre-claim field intake: Hinglish WhatsApp text and Hindi/Hinglish voice notes, cross-script SKU matching with calibrated abstention (`NEEDS_CLARIFICATION`), pre-submission slab and duplicate checks, and fail-closed guarded salesman replies before human approval.

## Honest Limitations

- **Residual unmatched Devanagari paraphrases on `holdout4` (`15/20` overall, `4/8` Devanagari):** `bge-m3` keeps `0` wrong matches and `1.0` abstain recall on blind queries, though half of blind Devanagari paraphrases still trigger a safe clarification question rather than auto-matching.
- **Synthetic TTS Hindi voice note (`case2_gupta_hindi.ogg`):** Synthetic TTS renders `"पैंतीस पेटी"` as `"पैंटीस पेटी"` in `whisper-large-v3-turbo`, so the pipeline enters clarification rather than guessing the quantity.
- **In-process background worker queue:** `create_app()` processes `POST /webhooks/kapso` asynchronously on a daemon worker thread backed by SQLite `webhook_jobs` (`GET /jobs/{job_id}`); scaling across multiple FastAPI workers would require an external broker.
- **Dry-run WhatsApp outbox:** Live Kapso sends are disabled by policy (`DryRunOutbox`); outbound messages are guard-checked and persisted locally in SQLite (`backend/store/db.py`).
