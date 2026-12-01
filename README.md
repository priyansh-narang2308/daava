Workflow: Indian FMCG distributor accounts teams reconcile brand scheme circulars against ERP billing CSVs and messy salesman WhatsApp text, voice notes, and challans to recover earned trade-promotion payouts without missing deadlines or leaking duplicate claims.
Input: Synthetic brand scheme rules, distributor ERP billing CSVs, Hinglish and Devanagari WhatsApp messages, Ogg/Opus voice notes (`openai/whisper-large-v3-turbo`), and delivery challan or invoice references.
Action: Extracts entities, matches colloquial Hindi/Hinglish descriptions to canonical SKUs with calibrated abstention (`NEEDS_CLARIFICATION`), computes deterministic slab payouts with partial-bill holds (`ON_HOLD`) and duplicate blocking, drafts guard-checked replies (`fastino/gliguard-LLMGuardrails-300M`), and routes high-value claims to human approval (`APR-xxxx`).
Proof: Offline pytest and secret-scan suites in `apps/daava` and `starter_kit` (`./scripts/check.sh`), live local SIE 5-case vertical slice (`apps/daava/evals/results/vertical_slice_20261201_131023.json`), and split retrieval/abstention ablations (`apps/daava/evals/results/calibration_dev_20261201_181624.json`, `apps/daava/evals/results/matching_ablation_test_20261201_030409.json`, `apps/daava/evals/results/matching_ablation_holdout2_20261201_030857.json`, `apps/daava/evals/results/matching_ablation_holdout3_20261201_113119.json`, `apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json`).

# Daava (Infer-a-Thon 2026, Track 1)

Distributor-side proactive trade-entitlement recovery agent for Indian FMCG distribution businesses.

Full product README, architecture breakdown, verified local SIE tables, and limitations: [apps/daava/README.md](apps/daava/README.md).

## Quickstart

```bash
# 1. Start zero-spend local SIE server on 127.0.0.1:8090
./start_sie_local.sh

# 2. Run offline verification (starter_kit + apps/daava + secret scan)
./scripts/check.sh

# 3. Run live local SIE checks and 5-case end-to-end slice
cd apps/daava
uv run pytest -m live_local -q
uv run python scripts/demo_vertical_slice.py
```

## Measured Summary (Synthetic Data, Local SIE `$0`)

- **End-to-end 5-case vertical slice ([vertical_slice_20261201_131023.json](apps/daava/evals/results/vertical_slice_20261201_131023.json)):** `21.2s` total, all 5 cases plus retry deduplication pass (`6` `gliguard` calls `served_by=local`).
- **Local SIE model latencies (`served_by=local`):**
  - `BAAI/bge-m3`: `18.34s` cold / `0.044s` warm ([sie_smoke_20261130-222712.json](apps/daava/evals/results/sie_smoke_20261130-222712.json))
  - `Qwen/Qwen3-Reranker-0.6B`: `11.67s` cold / `0.184s` warm ([sie_smoke_20261130-230856.json](apps/daava/evals/results/sie_smoke_20261130-230856.json))
  - `urchade/gliner_multi_pii-v1`: `9.5s` cold / `0.197s` warm ([sie_smoke_20261130-222731.json](apps/daava/evals/results/sie_smoke_20261130-222731.json))
  - `openai/whisper-large-v3-turbo`: `33.83s` cold / `6.247s` warm ([sie_smoke_20261201-115357.json](apps/daava/evals/results/sie_smoke_20261201-115357.json))
  - `fastino/gliguard-LLMGuardrails-300M`: `11.19s` cold / `0.059s` warm ([sie_smoke_20261201-130607.json](apps/daava/evals/results/sie_smoke_20261201-130607.json))
- **Matching & abstention benchmark ([MATCHING_ABLATION.md](docs/evals/MATCHING_ABLATION.md)):** `dev` (`n=25`) `16/16` (`0` wrong); `test` (`n=29`) `20/23` (`0` wrong, `p50=357ms`); blind `holdout3` (`n=39`) `5/23` (`0` wrong); blind `holdout4` (`n=37`) **`15/20` (`75%` coverage, `0` wrong, `1.0` abstain recall)** with `exact+bge-m3` (`p50=303.4ms`); reranker retired by default ([RERANKER_DECISION.md](docs/implementation/decisions/RERANKER_DECISION.md)).

<a id="what-already-exists"></a>
## What Already Exists

Closest existing product: **VipraTech Claim Recovery for Distributors** ([https://vipratech.in/use-cases/distributor-claim-recovery/](https://vipratech.in/use-cases/distributor-claim-recovery/)), plus brand-side tools VipraTech Scheme Claims Settlement, Bizom TPM, BeatRoute DMS, and FieldAssist FAi DMS Agent. See [COMPETITOR_STATEMENT.md](docs/implementation/COMPETITOR_STATEMENT.md) and [12_SOURCE_REGISTER.md](research/pre_december_5/12_SOURCE_REGISTER.md).

## Key Directories

- `apps/daava/`: Python backend (`FastAPI`, deterministic slab engine, hybrid SKU matcher, voice & guard pipelines), synthetic fixtures, and eval suite
- `docs/implementation/`: architecture, progress ledger, competitor statement, decisions
- `docs/evals/`: matching & extraction ablation reports
- `starter_kit/`: reference scaffold (`29` baseline tests)
