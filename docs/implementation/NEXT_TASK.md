# Next task

**Waiting on a user decision (DECISION-06, from DAAVA-052).** On the frozen test split, the SIE matcher (bge-m3 + Qwen3 reranker) was as safe as exact aliases but no better: both 20/23 correct, 0 wrong. On dev it was better (20 vs 15). CLAUDE.md requires a model to beat its deterministic baseline on held-out data. Options:
1. **Keep the SIE matcher and measure it properly:** a new held-out set of ~40 paraphrase-heavy messages, written without looking at the alias list (ideally by a teammate), scored once. Recommended; cheap, $0.
2. **Fall back to exact aliases + clarification questions** for SKU matching. SIE stays for GLiNER spans, party matching and other jobs.

Full numbers: `docs/evals/MATCHING_ABLATION.md`.

Last done: DAAVA-051 (calibration on dev; min_sim 0.78, margin 0.095; deterministic pack-size cue) and DAAVA-052 (ablation on test, run once).

## After that (suggested)
1. DAAVA-015: SQLite store + append-only audit log (claims are in memory today).
2. Move webhook processing to a background task before any real Kapso number (Kapso retries at +0/+10/+40 s).
3. DAAVA-014: JSON Schemas (moved after the slice).

## Open user actions
- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`.
- APPROVAL-D (local audio). Voice uses Kapso's transcript today.
- DECISION-01, 02 (guard model; the deterministic guard stands in), 04, 05 in RISK_AND_BLOCKER_REGISTER.md.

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
