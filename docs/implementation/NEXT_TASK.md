# Next task

> **Handoff 2026-12-01:** work moved to Antigravity. Start with [docs/HANDOFF_2026-12-01_ANTIGRAVITY.md](../HANDOFF_2026-12-01_ANTIGRAVITY.md).

**Status (2026-12-02): All 80 backlog tasks complete and verified (`origin/main`, `https://github.com/priyansh-narang2308/daava`). Ready for final portal submission (deadline 2026-12-07).**

Completed on 2026-12-01 / 2026-12-02:
- `DAAVA-040, 044, 046` (Page-aware PDF ingestion, circular extraction + grounded verifier, `POST /circulars/extract`)
- `DAAVA-029` (Deterministic multilingual explanation builder `engine/explain.py`, `ClaimDossier.explanations`, console rendering)
- `DAAVA-079` (Security hardening pass, size limits, headers, traversal/blank guards, PII/key redaction, `SECURITY_AUDIT.md` checked off)
- `DAAVA-043, 049` (Decimal ERP ledger CSV ingestion with row-level error reporting, `POST /ledger/import`, deterministic `resolve_scheme` with tie abstention)
- `DAAVA-075` (Canonical 5 demo-case fixtures `data/demo/cases.json` + end-to-end `test_demo_cases.py`)
- `DAAVA-071 … 074` (Unified E2E evaluation, ablation, and cold/warm latency harness `evals/run_evals.py` + `docs/evals/E2E_EVALUATION.md`)
- `DAAVA-053 … 055, 062, 042` (Typed agent tools + Ollama/Scripted planner + 5 verifiers, SSRF-safe Kapso media downloader, local Tesseract OCR, Document Workbench UI, `create_app` persistence check)
- `DAAVA-078, 080` (User deck & video prepared, GitHub history scrubbed & secret alert resolved, `git archive` exclusions verified, clean-clone `./scripts/check.sh` passed)

## Open user actions
- `apps/daava/backend/.env` updated to `SIE_BASE_URL=http://127.0.0.1:8090` for one-command local startup.
- Submit GitHub repo URL, deck, and demo video on the Infer-a-Thon portal before December 7, 2026.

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
