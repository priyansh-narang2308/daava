# Next task

**DAAVA-006: Mark overclaims and fabricated numbers in existing docs.** Waiting for "Execute DAAVA-006".

Last done: DAAVA-005 (2026-12-01). DAAVA-030 (SIE smoke) also done, out of order. See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- APPROVAL-D (local audio) in RISK_AND_BLOCKER_REGISTER.md.
- DECISION-01…05 in RISK_AND_BLOCKER_REGISTER.md. DECISION-03 (demo numbers) is needed by DAAVA-007.

## DAAVA-006 summary (full fields in TASK_BACKLOG.md)
- **Change:** add a dated audit banner at the top of `docs/REQUIREMENTS_TRACEABILITY.md`, `EVALUATION_PLAN.md`, `DEMO_SCRIPT.md`, `RISK_REGISTER.md`, `ARCHITECTURE.md` and `PROJECT_DECISION.md`, pointing to `docs/implementation/`; mark each unsupported number inline `[unmeasured]`. Additions only: no original sentence removed.
- **Done when:** every listed file starts with the banner and `git diff` shows additions only.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run `./scripts/check.sh`.
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
