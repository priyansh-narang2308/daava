# Next task

**DAAVA-014: Export JSON Schemas for the dossier and outbound payload.** Waiting for "Execute DAAVA-014".

Last done: DAAVA-013 (2026-12-01). DAAVA-009…013 (domain models) done in one run; DAAVA-030 (SIE smoke) done earlier. See IMPLEMENTATION_PROGRESS.md.

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`. The backend refuses to start until then (DAAVA-001 working as intended).
- APPROVAL-D (local audio) in RISK_AND_BLOCKER_REGISTER.md. Voice currently relies on Kapso's transcript (`TranscriptSource.KAPSO`).
- DECISION-01, 02, 04, 05 in RISK_AND_BLOCKER_REGISTER.md (DECISION-03 resolved).

## DAAVA-014 summary (full fields in TASK_BACKLOG.md)
- **Change:** generate JSON Schema from the Pydantic models (`Claim`, `OutboundMessage`, and the dossier once DAAVA-058 defines it) in `apps/daava/backend/models/schemas.py`; commit them under `apps/daava/schemas/*.json`.
- **Note:** `Money` serialises as a string and `Quantity` as `{value, unit}`; the schema must say so (custom core schemas in `models/money.py`).
- **Done when:** schemas committed and `test_schemas_in_sync.py` fails if a model changes without regenerating them.

## Execution protocol (every task)
1. Re-verify the task's "Current state" against the code.
2. Implement only that task.
3. Add the listed tests and run `./scripts/check.sh`.
4. No paid calls, live sends, downloads without approval, secrets in output, hard-coded demo results or fabricated numbers.
5. Update IMPLEMENTATION_PROGRESS.md and this file.
6. Report, then stop until the next "Execute DAAVA-0NN".
