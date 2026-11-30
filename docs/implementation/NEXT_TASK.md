# Next task

**DAAVA-009: Money and quantity value types.** Waiting for "Execute DAAVA-009".

Last done: DAAVA-008 (2026-12-01). DAAVA-030 (SIE smoke) also done, out of order. See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- APPROVAL-D (local audio) in RISK_AND_BLOCKER_REGISTER.md.
- DECISION-01, 02, 04, 05 in RISK_AND_BLOCKER_REGISTER.md (DECISION-03 resolved).

## DAAVA-009 summary (full fields in TASK_BACKLOG.md)
- **Change:** `apps/daava/backend/models/money.py` with `Money` (Decimal, INR, paise-exact) and `Quantity` (Decimal + unit case/piece). Parse via `kit.india.parse_amount`, format via `kit.india.fmt_inr`.
- **Rules from RULES_SPEC.md §0:** floats rejected at construction; rounding ROUND_HALF_UP to 0.01 through one helper only; case quantities are whole numbers (a fractional case count is invalid input, not rounded).
- **Done when:** `Money("12 hazaar") == Money("12000")`; float input raises; `fmt_inr` gives `₹12,000.00`; `test_money.py` covers parsing, rounding, float rejection, Devanagari digits.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run `./scripts/check.sh`.
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
