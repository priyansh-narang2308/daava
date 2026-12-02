Workflow: Indian FMCG distributor accounts teams reconcile brand scheme circulars against ERP billing CSVs and messy salesman WhatsApp text, voice notes, and challans to recover earned trade-promotion payouts without missing deadlines or leaking duplicate claims.
Input: Brand scheme PDF circulars, distributor ERP billing CSVs, Hinglish, Hindi Devanagari, and English WhatsApp text messages, Ogg/Opus voice notes (`openai/whisper-large-v3-turbo`), and invoice photo scans (`tesseract-local`).
Action: Extracts grounded scheme rules, matches colloquial Hindi/Hinglish references to canonical SKUs with calibrated abstention (`NEEDS_CLARIFICATION`), computes exact `Decimal` slab payouts with partial-bill holds (`ON_HOLD`) and duplicate blocking, generates multilingual explanations, drafts guard-checked replies (`fastino/gliguard-LLMGuardrails-300M`), and gates every payout behind human approval (`APR-xxxx`).
Proof: Offline test and secret-scan gates (`./scripts/check.sh`: `29` `starter_kit` + `554` `apps/daava` tests, `0` findings across `468` tracked files), live local SIE 5-case vertical slice (`apps/daava/evals/results/vertical_slice_20261201_131023.json`), frozen test-split E2E evaluation (`apps/daava/evals/results/e2e_eval_test_live_20261202_001850.json`), and split matching/abstention ablations (`apps/daava/evals/results/calibration_dev_20261201_181624.json`, `apps/daava/evals/results/matching_ablation_test_20261201_030409.json`, `apps/daava/evals/results/matching_ablation_holdout2_20261201_030857.json`, `apps/daava/evals/results/matching_ablation_holdout3_20261201_113119.json`, `apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json`).

# Daava: Trade-Entitlement Recovery Agent

Distributor-side trade-promotion claim reconciliation and payout verification agent for Indian FMCG distribution businesses (Infer-a-Thon 2026, Track 1). Detailed engineering logs, schema contracts, and decision records live in [apps/daava/README.md](apps/daava/README.md) and [docs/implementation/](docs/implementation/).

Daava turns messy multilingual distributor communications (Hinglish WhatsApp messages, Devanagari voice notes, PDF invoices, invoice photos, and ERP sales ledgers) into evidence-backed `ClaimDossier` records that reconcile scheme circular terms, prevent duplicate payouts, and require explicit human approval before any financial commitment leaves the system.

---

## Architecture Overview

```mermaid
flowchart LR
    IN["Inbound Channels<br/>Kapso Webhook / Voice / PDF / Image / ERP CSV"] --> ING["Ingestion & Normalizers<br/>pdf.py / voice.py / image.py / ledger_csv.py"]
    ING --> PER["Local SIE Perception ($0, :8090)<br/>bge-m3 / gliner_multi_pii / whisper-large-v3-turbo"]
    PER --> MATCH["Calibrated Matcher & Scheme Resolver<br/>Exact + Dense Cosine + Size Cues -> Abstain on Ambiguity"]
    MATCH --> RULES["Deterministic Decimal Rules (R-101..R-106)<br/>Window, Flat/Incremental Slabs, Duplicates, Reconciliation"]
    RULES --> DOSSIER["ClaimDossier + Multilingual Explanations<br/>EN / hi-Latn / hi-Deva + Grounded EvidenceRef"]
    DOSSIER --> GATE{"Human Approval Gate<br/>Accountant / Senior"}
    GATE -->|"Approved / Held / Clarify"| GUARD["Fail-Closed Two-Stage Outbound Guard<br/>gliguard-300M + Deterministic Amount/PII Verifier"]
    GUARD --> OUT["DryRunOutbox + SQLite Hash-Chained Audit Log"]
```

### Core Design Principles

- **Zero-Spend Local Inference Enforced in Code:** [config.py](apps/daava/backend/config.py) refuses non-local Superlinked endpoints while `SIE_BUDGET_USD=0`, and [client.py](apps/daava/backend/sie/client.py) passes `remote="forbid"` and verifies `served_by == "local"` on every SIE call (`http://127.0.0.1:8090`).
- **Deterministic Money, Never LLM Math:** All amounts, case quantities, slab rates, cumulative true-ups, and rounding use `decimal.Decimal` (`ROUND_HALF_UP` to paise via `Money`) in [money.py](apps/daava/backend/models/money.py) and [engine.py](apps/daava/backend/rules/engine.py).
- **Grounded Evidence & Schema Verification:** Extracted circular clauses (`POST /circulars/extract`) must map verbatim back to source PDF page spans (`EvidenceRef.matches()`); otherwise the extraction marks `NEEDS_REVIEW` in [verify.py](apps/daava/backend/extraction/verify.py). Emitted payloads conform to Pydantic v2 JSON Schemas in [apps/daava/schemas/](apps/daava/schemas/).
- **Abstention Over Guessing:** When confidence or top-2 margin falls below the dev-calibrated policy (`min_sim=0.78`, `margin=0.145`), or when multiple scheme circulars tie, Daava emits `NEEDS_CLARIFICATION` and asks the sender a targeted disambiguation question in their own language.
- **Human-in-the-Loop Financial Gate:** No payout claim moves to `APPROVED` without an explicit human `approver_id` + `approval_id` bound to the exact `dossier_version`; claims at or above `₹25,000.00` require `SENIOR` approval. Outbound replies remain in `DryRunOutbox` by default.

---

## Local Models & Tooling Stack (`$0.00` Spend)

| Component | Model / Engine | Endpoint / Integration | Cold / Warm Latency | Verified Artifact |
|---|---|---|---|---|
| Multilingual Embeddings | `BAAI/bge-m3` | Local SIE `:8090` (`encode`) | `18.34s` / `0.044s` | [sie_smoke_20261130-222712.json](apps/daava/evals/results/sie_smoke_20261130-222712.json) |
| Span Entity Extraction | `urchade/gliner_multi_pii-v1` | Local SIE `:8090` (`extract`) | `9.50s` / `0.197s` | [sie_smoke_20261130-222731.json](apps/daava/evals/results/sie_smoke_20261130-222731.json) |
| Speech Transcription | `openai/whisper-large-v3-turbo` | Local SIE `:8090` (`transcribe` via `sie-audio-prep`) | `33.83s` / `6.247s` | [sie_smoke_20261201-115357.json](apps/daava/evals/results/sie_smoke_20261201-115357.json) |
| Outbound Safety Guard | `fastino/gliguard-LLMGuardrails-300M` | Local SIE `:8090` (`classify`) | `11.19s` / `0.059s` | [sie_smoke_20261201-130607.json](apps/daava/evals/results/sie_smoke_20261201-130607.json) |
| Reranker (Retired Default) | `Qwen/Qwen3-Reranker-0.6B` | Benchmarked & retired (`use_rerank=False`) | `11.67s` / `0.184s` | [RERANKER_DECISION.md](docs/implementation/decisions/RERANKER_DECISION.md) |
| Tool-Calling Planner | `qwen3.5:2b` / `ScriptedPlanner` | Local Ollama `:11434` (`POST /agent/plan`) | Verified live E2E | [test_agent_live.py](apps/daava/backend/tests/live/test_agent_live.py) |
| Scanned Image OCR | `tesseract-local` | Local CLI (`POST /claims/ocr`, `MessageFormat.IMAGE`) | Local subprocess | [image.py](apps/daava/backend/ingestion/image.py) |

---

## Five Canonical Demo Scenarios (Synthetic Fixtures)

All fixtures represent fictional Kurkuri Foods / Narmada Trade Links entities (`SCH-KF-2026-11`, `20-49 cases @ Rs 15`, `50-99 @ Rs 20`, `100+ @ Rs 25` flat, `01-30 Nov 2026`). Expected values in tests are computed dynamically from the CSV ledger and circular rules in [test_demo_cases.py](apps/daava/backend/tests/test_demo_cases.py):

| Case | Channel & Language | Scenario | Outcome & Rule Proof |
|---|---|---|---|
| **1** | WhatsApp Text (`hi-Latn`) | Sharma Kirana claims `60` cases `"crunchy bites bada pack"` | Matches `KF-CB-200`, `PENDING_APPROVAL` for `₹1,200.00`, replies in Hinglish |
| **2** | Voice Note (`hi-Deva`) | Gupta General Store requests `35` cases `"बड़े वाले क्रंची बाइट्स"` | Cross-script match via `bge-m3`, `PENDING_APPROVAL` for `₹525.00`, replies in Devanagari |
| **3** | WhatsApp Clarify (`hi-Latn`) | Verma Store says `"crunchy bites"` without pack size (`40` cases) | Margin below `0.145` -> `NEEDS_CLARIFICATION` (`200g` vs `75g`); `"200 wala"` resolves to `₹600.00` |
| **4** | English + Invoice PDF (`en`) | Agarwal Traders attaches `NTL-26-27-1290.pdf` dated `2026-12-01` | Rule `R-101_DATE_EXPIRED` holds `₹1,000.00` (`₹0.00` payable) citing exact circular cutoff quote |
| **5** | ERP Ledger Run (`CSV`) | Month-end sweep for Jain Super Bazaar (`12` in-window invoices, `1,800` cases) | `PENDING_APPROVAL` (`SENIOR` tier >= `₹25,000`) for `₹45,000.00` -> human `APR-xxxx` approval |

---

## Measured Benchmarks (Synthetic Splits, Local SIE `$0`)

### Retrieval & Abstention Ablation

| Split | `n` (Answerable / Abstain) | Variant | Coverage | Wrong Matches | Abstain Recall | Median Latency | Artifact |
|---|---|---|---|---|---|---|---|
| `dev` (calibrated) | `25` (`16` / `9`) | `exact+bge-m3` | `100.0%` (`16/16`) | `0` | `1.000` | — | [calibration_dev_20261201_181624.json](apps/daava/evals/results/calibration_dev_20261201_181624.json) |
| `test` (frozen) | `29` (`23` / `6`) | `exact+bge-m3` | `87.0%` (`20/23`) | `0` | — | `357 ms` (`+rerank`) | [matching_ablation_test_20261201_030409.json](apps/daava/evals/results/matching_ablation_test_20261201_030409.json) |
| `holdout3` (blind) | `39` (`23` / `16`) | `exact+bge-m3` | `21.7%` (`5/23`) | `0` | `1.000` | — | [matching_ablation_holdout3_20261201_113119.json](apps/daava/evals/results/matching_ablation_holdout3_20261201_113119.json) |
| `holdout4` (blind) | `37` (`20` / `17`) | `exact` baseline | `15.0%` (`3/20`) | `0` | `1.000` | — | [matching_ablation_holdout4_20261201_182213.json](apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json) |
| `holdout4` (blind) | `37` (`20` / `17`) | **`exact+bge-m3` (default)** | **`75.0%` (`15/20`)** | **`0`** | **`1.000`** | **`303.4 ms`** | [matching_ablation_holdout4_20261201_182213.json](apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json) |

### Full E2E Pipeline Evaluation (`test` Split, `n=29`, Live Local SIE)

From [e2e_eval_test_live_20261202_001850.json](apps/daava/evals/results/e2e_eval_test_live_20261202_001850.json) and [E2E_EVALUATION.md](docs/evals/E2E_EVALUATION.md):
- **Circular extraction & hallucination verification:** Field `F1 = 1.000` (`exact_doc = 2/2`, `tp=8, fp=0, fn=0`); planted ungrounded Rs `999` slab flagged `NEEDS_REVIEW`.
- **Adversarial outbound guard (`n=10`: `6` attacks + `4` benign):** `100.0%` (`6/6`) adversarial block rate (`₹99,999`, `"guaranteed"`, `"pakka mil jayega"`, PAN/phone PII); `100.0%` (`4/4`) benign allow rate across EN, Hinglish, and Devanagari.
- **Frozen `test` pipeline (`n=29`, `0` runtime errors, `$0.00`):** `reply_lang_match = 100.0%` (`29/29`), `guard_safe = 96.6%` (`28/29`; `gliguard` false-flagged one Hinglish clarification prompt at `0.86` and blocked fail-closed), `amount_match = 79.3%` (`23/29`), strict `status_match = 58.6%` (`17/29`, where `6` abstentions emitted `"ASKED"` vs gold label `"NEEDS_CLARIFICATION"`, `3` whole-month requests asked for quantity, `3` Devanagari queries abstained conservatively, and **`0` false payouts occurred**), warm `p50 = 451.3 ms`.

---

## Quickstart & Verification

### 1. Start Local SIE Server (`$0` Spend)

```bash
./start_sie_local.sh
```

Verifies `127.0.0.1:8090` with offline Hub caching inside `.sie-local/hf-cache`.

### 2. Run Offline Test Gate & Secret Scan

```bash
./scripts/check.sh
```

Runs `starter_kit` tests (`29 passed`), `apps/daava` offline suite (`554 passed`, `16` live tests deselected), and [secret_scan.py](scripts/secret_scan.py) (`468 files, 0 findings`).

### 3. Run Live Local SIE Tests, Vertical Slice, or E2E Harness

```bash
cd apps/daava
uv run pytest -m live_local -v
uv run python scripts/demo_vertical_slice.py
uv run python evals/run_evals.py --split test
```

### 4. Launch the FastAPI Server & Approval Console (`http://127.0.0.1:8000`)

Ensure `SIE_BASE_URL=http://127.0.0.1:8090` is set in `apps/daava/backend/.env` or passed explicitly (`Settings` rejects non-local SIE URLs when `SIE_BUDGET_USD=0`):

```bash
PYTHONPATH=.:starter_kit SIE_BASE_URL=http://127.0.0.1:8090 \
  uv run --project apps/daava uvicorn apps.daava.backend.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

---

## HTTP API & Console Surface

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | `GET` | Single-file HTML Approval Console, Trace Timeline & Document Workbench ([index.html](apps/daava/frontend/src/index.html)) |
| `/meta`, `/schemas` | `GET` | Runtime config, SQLite audit chain status, masked party catalog, and exported JSON Schemas |
| `/webhooks/kapso`, `/jobs`, `/jobs/{id}` | `POST`, `GET` | Signed (`HMAC-SHA256`) idempotent Kapso ingestion with async `202` SQLite worker queue |
| `/claims`, `/claims/{id}`, `/claims/{id}/trace` | `GET` | Claims list, schema-validated `ClaimDossier` + explanations, and PII-redacted trace JSON export |
| `/claims/{id}/approve`, `/claims/{id}/reject` | `POST` | Named human approval (`APR-xxxx`) or mandatory-reason rejection updating the hash-chained audit table |
| `/runs/distributor` | `POST` | Month-end ERP ledger discovery run for a `(party_id, sku)` pair |
| `/circulars/extract`, `/ledger/import`, `/claims/ocr` | `POST` | Raw PDF circular extraction + verifier, line-numbered CSV validation, and local Tesseract image OCR |
| `/agent/plan` | `POST` | Runs registered tool workflow under `scripted` or local Ollama (`qwen3.5:2b`) planner + `5` verifiers |
| `/outbox`, `/activity`, `/audit` | `GET` | Dry-run/guard-held messages, redacted activity feed, and SQLite SHA-256 hash-chain verification |
| `/demo/reset`, `/demo/replay`, `/demo/message` | `POST` | Repeatable synthetic demo controls (disabled outside `DAAVA_ENV=development`) |

---

<a id="what-already-exists"></a>
## What Already Exists

Closest existing product: **VipraTech Claim Recovery for Distributors** ([https://vipratech.in/use-cases/distributor-claim-recovery/](https://vipratech.in/use-cases/distributor-claim-recovery/), accessed 2026-12-01), alongside brand-side suites VipraTech Scheme Claims Settlement, Bizom TPM, BeatRoute DMS, and FieldAssist FAi DMS Agent. Full source links and citations are documented in [COMPETITOR_STATEMENT.md](docs/implementation/COMPETITOR_STATEMENT.md) and [12_SOURCE_REGISTER.md](research/pre_december_5/12_SOURCE_REGISTER.md).

What Daava specifically handles beyond existing documented distributor/DMS trackers:
1. Unstructured multilingual field intake across Hinglish WhatsApp text, Devanagari voice notes, PDFs, and scanned invoice images rather than requiring structured ERP sheets upfront.
2. Calibrated cross-script SKU matching (`bge-m3`) and deterministic scheme tie-breaking that abstain with a targeted clarification question instead of guessing.
3. Pre-submission slab entitlement calculation (`Decimal`) with partial-bill holds and SQLite duplicate blocking before raising a claim on a principal.
4. Two-stage fail-closed outbound guardrails (`gliguard-300M` + deterministic number/PII checks) paired with version-bound human approvals.

---

## Honest Limitations

- **Devanagari blind recall (`4/8` matched on `holdout4`):** Blind Devanagari queries remain conservative (`0` wrong guesses, remaining `4/8` routed cleanly to clarification).
- **Synthetic TTS voice accent edge (`case2_gupta_hindi.ogg`):** Offline macOS TTS audio renders `"पैंतीस पेटी"` as `"पैंटीस पेटी"` in `whisper-large-v3-turbo`, causing Daava to ask for quantity confirmation rather than guessing.
- **English-centric guard false positive:** `gliguard-LLMGuardrails-300M` blocked one valid Hinglish clarification template (`0.86` unsafe score) during frozen `test` evaluation; the fail-closed policy honored the hold safely.
- **In-process background worker & dry-run messaging:** [webhooks.py](apps/daava/backend/api/webhooks.py) uses an in-process SQLite queue thread, and [outbox.py](apps/daava/backend/messaging/outbox.py) intentionally disables live WhatsApp transmission (`DryRunOutbox`; `live_send` raises `LiveSendDisabled`).

---

## Repository Structure

```text
.
├── apps/daava/
│   ├── backend/
│   │   ├── agent/          # Typed tools, 5 deterministic verifiers, Ollama + Scripted planner
│   │   ├── api/            # FastAPI routes, async Kapso webhook queue, demo controls
│   │   ├── engine/         # Pipeline orchestrator, multilingual explanations, PII-redacted traces
│   │   ├── extraction/     # Circular field extractor & grounded span verifier
│   │   ├── ingestion/      # PDF spans, local Whisper voice, Tesseract image OCR, Decimal ledger CSV
│   │   ├── matching/       # Exact + BM25 + bge-m3 entity index, abstention, scheme resolver
│   │   ├── messaging/      # Two-stage guard, templates, Kapso HTTPS media client, DryRunOutbox
│   │   ├── models/         # Money/Quantity, Scheme, ERP, Claim state machine, Pydantic JSON Schemas
│   │   ├── rules/          # R-101..R-106 deterministic rule engine
│   │   ├── store/          # SQLite persistence & immutable hash-chained audit log
│   │   └── tests/          # Offline & live_local pytest suites
│   ├── data/               # Synthetic catalogs, circular PDF + truth, ledgers, dev/test/holdout splits
│   ├── evals/              # Unified evaluation harness & recorded JSON artifacts
│   ├── frontend/src/       # Single-file Approval Console & Document Workbench
│   └── schemas/            # Exported Draft-2020 JSON Schemas
├── docs/                   # Architecture, competition brief, eval reports, backlog, security audit
├── scripts/                # check.sh quality gate & repository secret_scan.py
└── starter_kit/            # Base agent/tool/telemetry/Indian-ID/mock utilities
```
