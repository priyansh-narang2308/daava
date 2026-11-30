# Next task

**DAAVA-019 + DAAVA-021 → DAAVA-051: build a held-out message set, then calibrate the matching thresholds on its dev split.** Waiting for "Execute DAAVA-019".

Why this order: the vertical slice works end to end on local SIE (see IMPLEMENTATION_PROGRESS.md, 2026-12-01), but its abstention thresholds (min_sim 0.60, margin 0.06, option band 0.10) were set by hand on 4 fictional messages. Until they are tuned on a dev split and reported on a separate test split (with the reranker ablation, DAAVA-052), we cannot claim the SIE matcher is better than the BM25 + exact-alias baseline. That number is what judges will ask for.

Last done: the vertical slice (user's reorder, 2026-12-01): DAAVA-016/017/018, 022–028, 032–035, 037, 045, 047, 048, 050, 057–061, 063, slim 056/064. Commits `27daebb` … `1aa64b6`.

## After that (suggested)
1. DAAVA-052: ablation (exact+BM25 vs +bge-m3 vs +reranker), per language.
2. DAAVA-015: SQLite store + append-only audit log (claims are in memory today).
3. Move webhook processing to a background task before any real Kapso number (Kapso retries at +0/+10/+40 s).
4. DAAVA-014: JSON Schemas (moved after the slice).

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
