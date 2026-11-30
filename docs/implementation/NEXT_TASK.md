# Next task

**DAAVA-003: Create the Daava Python project.** Waiting for "Execute DAAVA-003".

Last done: DAAVA-002 (2026-11-30). See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- DECISION-01…05 in RISK_AND_BLOCKER_REGISTER.md. DECISION-03 (demo numbers) is needed by DAAVA-007.

## DAAVA-003 summary (full fields in TASK_BACKLOG.md)
- **Change:** uv project in `apps/daava` (Python 3.12) with `fastapi`, `uvicorn`, `pydantic>=2`, `sie-sdk==0.11.1`, `pypdf`, `httpx`; dev `pytest`. Use `starter_kit` as a local path dependency for `kit.*`. No OpenAI/Anthropic/ORM. pytest config with a `live_local` marker skipped by default.
- **Done when:** `cd apps/daava && uv run pytest -q` passes the existing tests and `import kit.india` works.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run both suites (`scripts/check.sh` once DAAVA-004 exists).
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
