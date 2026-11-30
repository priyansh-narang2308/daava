# Next task

**DAAVA-051 + DAAVA-052: calibrate the matching thresholds on `dev`, then report baseline vs SIE (ablation) once on `test`.** Waiting for "Execute DAAVA-051".

- Data is ready: `data/messages/messages.jsonl` (54 labelled, fictional), split frozen in `data/MANIFEST.json` (dev 25 / test 29). Load with `backend/evals/dataset.py`; `test` needs `final_report=True`.
- Calibrate min_sim / margin / option_band on dev against `expect.sku_text` (and `options` for asks). Optimise for **no wrong confident match** first, then fewest unnecessary questions.
- Ablation on test (once): exact+BM25 baseline vs +bge-m3 vs +Qwen3 reranker, per language, with abstention precision/recall and SIE latency. If a model does not beat the baseline, remove it (CLAUDE.md rule).
- Needs local SIE running (`./start_sie_local.sh`); $0.

Last done: DAAVA-019 and DAAVA-021 (2026-12-01). Also fixed a rules-engine status bug the labels exposed (ineligible SKU with no invoices is NO_ENTITLEMENT, not ON_HOLD).

## After that (suggested)
1. DAAVA-015: SQLite store + append-only audit log (claims are in memory today).
2. Move webhook processing to a background task before any real Kapso number (Kapso retries at +0/+10/+40 s).
3. DAAVA-014: JSON Schemas (moved after the slice).

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`.
- APPROVAL-D (local audio). Voice uses Kapso's transcript today.
- DECISION-01, 02 (guard model; the deterministic guard stands in), 04, 05 in RISK_AND_BLOCKER_REGISTER.md.

## How to see the slice
```
./start_sie_local.sh                                              # repo root
cd apps/daava && uv run python scripts/demo_vertical_slice.py     # live local SIE, dry-run outbox
cd apps/daava && uv run pytest -m live_local -q                   # live checks
```

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run `./scripts/check.sh`.
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
