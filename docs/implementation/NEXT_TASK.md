# Next task

**DAAVA-008: Write the scheme rules specification.** Waiting for "Execute DAAVA-008".

Last done: DAAVA-007 (2026-12-01). DAAVA-030 (SIE smoke) also done, out of order. See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- APPROVAL-D (local audio) in RISK_AND_BLOCKER_REGISTER.md.
- DECISION-01, 02, 04, 05 in RISK_AND_BLOCKER_REGISTER.md (DECISION-03 resolved).

## DAAVA-008 summary (full fields in TASK_BACKLOG.md)
- **Change:** write `docs/implementation/RULES_SPEC.md` defining R-101 validity window, R-102 slab, R-103 duplicate, R-104 eligibility, R-105 ledger reconciliation and R-106 approval threshold: inputs, Decimal rounding (ROUND_HALF_UP to paise), IST dates, inclusive/exclusive boundaries, reason-code strings, 2+ worked examples each.
- **Must agree with** DEMO_CASES_SPEC.md (flat slab payout, window 1–30 Nov inclusive, `R-101_DATE_EXPIRED`) and settle GST (not added unless the circular states it) and the high-value threshold for senior approval.
- **Done when:** every rule has formula, boundaries, worked examples and reason code; the examples become parametrised tests in DAAVA-022…027.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run `./scripts/check.sh`.
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
