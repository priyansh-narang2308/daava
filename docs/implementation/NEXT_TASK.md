# Next task

> **Handoff 2026-12-01:** work moved to Antigravity. Start with [docs/HANDOFF_2026-12-01_ANTIGRAVITY.md](../HANDOFF_2026-12-01_ANTIGRAVITY.md).

**Next: DAAVA-077 + DAAVA-076 (Item 1 sub-step 3 + Item 2: "What already exists" competitor statement with cited URLs + repository README with mandatory 4 lines).**

Plan:
1. Write `docs/implementation/COMPETITOR_STATEMENT.md` (and `research/pre_december_5/12_SOURCE_REGISTER.md` source rows) citing verified public URLs (`https://vipratech.in/use-cases/distributor-claim-recovery/`, `https://vipratech.in/use-cases/distributor-scheme-claims/`, `https://bizom.com/trade-promotion-management/`, `https://beatroute.io/platform/distributor-management-system/`, `https://www.fieldassist.com/agentic-ai-in-dms`), naming **VipraTech — Claim Recovery for Distributors** as closest existing product and stating strictly what Daava handles that it does not.
2. Create root `README.md` (and `apps/daava/README.md`) opening verbatim with the 4 mandatory lines (`Workflow:`, `Input:`, `Action:`, `Proof:`), quickstart, verified local SIE architecture, measured numbers linked to result JSON files, and honest limitations.
3. Add `apps/daava/backend/tests/test_readme_header.py` verifying the exact 4-line header contract.

## After that (priority order per handoff §5)
1. **Frontend (DAAVA-065…070):** approval queue + trace/evidence console in `apps/daava/frontend/`.
2. **Raise matching coverage without adding wrong matches** (dev tuning -> confirm once on blind holdout-4, reranker decision).
3. **DAAVA-015:** SQLite store + append-only audit log.
4. **Webhook background queue** (Kapso retries at +0/+10/+40 s).
5. **DAAVA-014:** JSON Schemas for structured output.
6. **Video & deck** (`docs/DEMO_SCRIPT.md` updated with measured numbers).

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env` if still pointing to Serverless.
- APPROVAL-D resolved 2026-12-01 (local Whisper verified on `.wav` and `.ogg`).
- DECISION-02 & APPROVAL-B resolved 2026-12-01 (`fastino/gliguard-LLMGuardrails-300M` + deterministic verifier verified locally).
- DECISION-01, 04, 05 remain open in `RISK_AND_BLOCKER_REGISTER.md`.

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
