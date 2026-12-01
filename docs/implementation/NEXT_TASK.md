# Next task

> **Handoff 2026-12-01:** work moved to Antigravity. Start with [docs/HANDOFF_2026-12-01_ANTIGRAVITY.md](../HANDOFF_2026-12-01_ANTIGRAVITY.md).

**Next: DAAVA-014 (JSON Schemas for `Claim`, `ClaimDossier`, and `OutboundMessage` + `test_schemas_in_sync.py` + update `REQUIREMENT_IMPLEMENTATION_MATRIX.md`).**

Plan:
1. Create `apps/daava/backend/models/schemas.py` with typed Pydantic models matching Daava's live dossier/claim/outbound JSON contracts and an export helper writing `apps/daava/schemas/*.json`.
2. Export JSON Schemas via `model_json_schema()` and add `apps/daava/backend/tests/test_schemas_in_sync.py` enforcing zero schema drift and validating live generated dossiers + outbound messages.
3. Update `docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md` with current verified status across `REQ-01`..`REQ-13`, `D1`–`D6`, and `README`.

## After that (priority order per handoff §5)
1. **Submission polish (`DAAVA-078`, `DAAVA-079`, `DAAVA-080`):** Security pass, verification, recorded demo video + deck (`docs/DEMO_SCRIPT.md`).

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env` if still pointing to Serverless.
- APPROVAL-D resolved 2026-12-01 (local Whisper verified on `.wav` and `.ogg`).
- DECISION-02 & APPROVAL-B resolved 2026-12-01 (`fastino/gliguard-LLMGuardrails-300M` + deterministic verifier verified locally).
- DECISION-04 resolved 2026-12-01 (single-file console served by FastAPI at `apps/daava/frontend/src/index.html`).
- DECISION-01, 05 remain open in `RISK_AND_BLOCKER_REGISTER.md`.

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
