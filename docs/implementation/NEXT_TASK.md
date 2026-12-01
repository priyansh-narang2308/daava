# Next task

> **Handoff 2026-12-01:** work moved to Antigravity. Start with [docs/HANDOFF_2026-12-01_ANTIGRAVITY.md](../HANDOFF_2026-12-01_ANTIGRAVITY.md).

**Next: Handoff §5 item 4 — Raise SKU matching coverage without adding wrong matches (dev tuning + single-shot blind holdout-4 + reranker decision).**

Plan:
1. Analyze failure modes on `dev` (`n=25`) and known post-hoc `holdout2` blind misses (without ever tuning on `test`, `holdout2`, or `holdout3`), focusing on why 18/23 blind answerable queries in `holdout3` abstained instead of matching cleanly.
2. Experiment only on `dev` (`calibrate_abstention.py` / normalization / multilingual token overlap or span windowing) keeping zero wrong matches (`0` false positives) and high abstain recall.
3. Generate and freeze a fresh blind `holdout-4`, score once, and record the reranker keep/drop decision (`DAAVA-052` follow-up) plus results in `docs/evals/MATCHING_ABLATION.md`.

## After that (priority order per handoff §5)
1. **DAAVA-015:** SQLite store + append-only audit log.
2. **Webhook background queue** (Kapso retries at +0/+10/+40 s).
3. **DAAVA-014:** JSON Schemas for structured output.
4. **Video & deck** (`docs/DEMO_SCRIPT.md` updated with measured numbers).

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
