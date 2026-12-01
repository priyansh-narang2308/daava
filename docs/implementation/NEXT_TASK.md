# Next task

> **Handoff 2026-12-01:** work moved to Antigravity. Start with [docs/HANDOFF_2026-12-01_ANTIGRAVITY.md](../HANDOFF_2026-12-01_ANTIGRAVITY.md).

**Next (User / Submission): DAAVA-078 & DAAVA-080 (Recorded Demo Video & Deck with Measured Numbers, Final Submission Verification).**

Completed on 2026-12-01 / 2026-12-02 (ready for video/deck/verification):
- `DAAVA-040, 044, 046` (Page-aware PDF ingestion, circular extraction + grounded verifier, `POST /circulars/extract`)
- `DAAVA-029` (Deterministic multilingual explanation builder `engine/explain.py`, `ClaimDossier.explanations`, console rendering)
- `DAAVA-079` (Security hardening pass, size limits, headers, traversal/blank guards, PII/key redaction, `SECURITY_AUDIT.md` updated)
- `DAAVA-043, 049` (Decimal ERP ledger CSV ingestion with row-level error reporting, `POST /ledger/import`, deterministic `resolve_scheme` with tie abstention)
- `DAAVA-075` (Canonical 5 demo-case fixtures `data/demo/cases.json` + end-to-end `test_demo_cases.py`)
- `DAAVA-071 … 074` (Unified E2E evaluation, ablation, and cold/warm latency harness `evals/run_evals.py` + `docs/evals/E2E_EVALUATION.md`)

Plan:
1. (`DAAVA-078`) Update `docs/DEMO_SCRIPT.md` replacing `[planned target]` planning figures with actual measured numbers from `evals/results/e2e_eval_test_live_20261202_001850.json`, `evals/results/vertical_slice_*.json`, `matching_ablation_holdout4_*.json`, and `sie_smoke_*.json`, plus record the live console walkthrough & deck.
2. (`DAAVA-080`) Run final submission verification (`./scripts/check.sh`, `uv run pytest -m live_local -v`, end-to-end vertical slice, clean archive excluding `.env` / `.sie-local` / caches).

## After that (optional P2 / enhancements if time permits)
1. **Automated circular PDF field extraction (`DAAVA-044` / `046`)** or **Scanned photo/challan ingestion (`DAAVA-042`)** if user approves any extra model download.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env` if still pointing to Serverless.
- APPROVAL-D resolved 2026-12-01 (local Whisper verified on `.wav` and `.ogg`).
- DECISION-02 & APPROVAL-B resolved 2026-12-01 (`fastino/gliguard-LLMGuardrails-300M` + deterministic verifier verified locally).
- DECISION-04 resolved 2026-12-01 (single-file console served by FastAPI at `apps/daava/frontend/src/index.html`).
- DECISION-01, 05 remain open in `RISK_AND_BLOCKER_REGISTER.md`.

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
