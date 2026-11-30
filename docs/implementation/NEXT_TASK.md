# Next task

**DAAVA-002: Track a safe `.env.example`.** Waiting for "Execute DAAVA-002".

Last done: DAAVA-001 (2026-11-30). See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- DECISION-01…05 in RISK_AND_BLOCKER_REGISTER.md. DECISION-03 (demo numbers) is needed by DAAVA-007.

## DAAVA-002 summary (full fields in TASK_BACKLOG.md)
- **Change:** add a `!.env.example` negation to `.gitignore`; create `apps/daava/backend/.env.example` with every Settings key and empty secrets, plus `SIE_BASE_URL=http://127.0.0.1:8090` and `SIE_BUDGET_USD=0`.
- **Done when:** `git check-ignore` ignores `.env` but not `.env.example`, and the example holds no real value.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run both suites (`scripts/check.sh` once DAAVA-004 exists).
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
