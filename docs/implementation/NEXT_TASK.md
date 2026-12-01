# Next task

> **Handoff 2026-12-01:** work moved to Antigravity. Start with [docs/HANDOFF_2026-12-01_ANTIGRAVITY.md](../HANDOFF_2026-12-01_ANTIGRAVITY.md).

**Next: DAAVA-036 + DAAVA-037 (Guard model under zero spend, Item 1 sub-step 2).** User already approved downloading `fastino/gliguard-LLMGuardrails-300M` (~300 MB) into `.sie-local/hf-cache` (`APPROVAL-B` / `DECISION-02`).

Plan:
1. Write `docs/implementation/decisions/GUARD_MODEL.md` (`DAAVA-036`).
2. Download `fastino/gliguard-LLMGuardrails-300M` into `.sie-local/hf-cache` and smoke-test it on local SIE (`127.0.0.1:8090`, Apple MPS, `$0`).
3. Wire the SIE guard check + existing deterministic financial/promise/PII rules in `backend/messaging/guard.py` (`DAAVA-037`), strictly fail-closed, with offline + live tests.

## After that (priority order per handoff §5)
1. **DAAVA-077 ("What already exists"):** cited closest commercial product comparison with verified URLs.
2. **DAAVA-076 (README):** 4 mandatory first lines (`Workflow:` / `Input:` / `Action:` / `Proof:`), quickstart, measured numbers with source JSON paths.
3. **Frontend (DAAVA-065…070):** approval queue + trace/evidence console in `apps/daava/frontend/`.
4. **Raise matching coverage without adding wrong matches** (dev tuning -> confirm once on blind holdout-4, reranker decision).
5. **DAAVA-015:** SQLite store + append-only audit log.
6. **Webhook background queue** (Kapso retries at +0/+10/+40 s).
7. **DAAVA-014:** JSON Schemas for structured output.
8. **Video & deck** (`docs/DEMO_SCRIPT.md` updated with measured numbers).

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env` if still pointing to Serverless.
- APPROVAL-D resolved 2026-12-01 (local Whisper verified on `.wav` and `.ogg`).
- DECISION-01, 04, 05 in `RISK_AND_BLOCKER_REGISTER.md` (DECISION-02 approved for `gliguard` test).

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
