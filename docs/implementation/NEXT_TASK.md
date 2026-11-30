# Next task

**DAAVA-007: Freeze one canonical set of five demo cases.** Waiting for "Execute DAAVA-007". **Needs DECISION-03 (team sign-off on demo numbers/products).**

Last done: DAAVA-006 (2026-12-01). DAAVA-030 (SIE smoke) also done, out of order. See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- APPROVAL-D (local audio) in RISK_AND_BLOCKER_REGISTER.md.
- DECISION-01…05 in RISK_AND_BLOCKER_REGISTER.md. DECISION-03 (demo numbers) is needed by DAAVA-007.

## DAAVA-007 summary (full fields in TASK_BACKLOG.md)
- **Change:** write `docs/implementation/DEMO_CASES_SPEC.md`: the 5 cases with input format, language, expected status, reason codes, and expected entitlement as a formula over fixture data (not a hard-coded result). Fictional brands and parties. Covers >=3 formats and >=2 languages; maps each official demo bullet (D1–D6) to a case.
- **Conflicts to settle:** ₹1,200 vs ₹1,040 totals; "biscuit" vs "Maggi" (real brand); dates Nov 18 vs Nov 25/28; abstention margin 0.10 vs 0.15 (defer to calibration, DAAVA-051).
- **Done when:** every official demo bullet maps to a case and every expected amount is derivable by hand from fixture rows.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run `./scripts/check.sh`.
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
