# Next task

**DAAVA-004: One-command check script.** Waiting for "Execute DAAVA-004".

Last done: DAAVA-003 (2026-11-30). DAAVA-030 (SIE smoke) ran early on request and is **partial**: encode + extract work; score needs APPROVAL-C, voice needs APPROVAL-D. See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- APPROVAL-C (reranker re-download) and APPROVAL-D (local audio) in RISK_AND_BLOCKER_REGISTER.md.
- DECISION-01…05 in RISK_AND_BLOCKER_REGISTER.md. DECISION-03 (demo numbers) is needed by DAAVA-007.

## DAAVA-004 summary (full fields in TASK_BACKLOG.md)
- **Change:** `scripts/check.sh` runs the starter_kit tests, the Daava tests (`cd apps/daava && uv run pytest -q`) and, once DAAVA-005 exists, the secret scan. `set -euo pipefail`, no network, one summary line per suite.
- **Done when:** it exits 0 on a clean tree and non-zero when a test is broken on purpose.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run both suites (`scripts/check.sh` once DAAVA-004 exists).
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
