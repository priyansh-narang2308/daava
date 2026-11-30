# Next task

**DAAVA-005: Secret scanner for the working tree.** Waiting for "Execute DAAVA-005".

Last done: DAAVA-004 (2026-11-30). DAAVA-030 (SIE smoke) also done, out of order. See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- APPROVAL-D (local audio) in RISK_AND_BLOCKER_REGISTER.md.
- DECISION-01…05 in RISK_AND_BLOCKER_REGISTER.md. DECISION-03 (demo numbers) is needed by DAAVA-007.

## DAAVA-005 summary (full fields in TASK_BACKLOG.md)
- **Change:** `scripts/secret_scan.py` (stdlib) scans tracked + staged files for key-shaped values (sk-*, long hex/base64 near KEY/TOKEN/SECRET, `API=`); allow-lists vendor docs under `research/_sources/**` and fictional PII fixtures; prints path:line and type only, never the value. `check.sh` already calls it once it exists.
- **Done when:** a planted fake key is reported without its value, and the current tree passes.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run `./scripts/check.sh`.
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
