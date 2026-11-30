# Next task

**Fix family-name aliases (needs your OK: it changes frozen dev/test labels).** Waiting for a go-ahead.

Holdout-2 (blind-written, scored once) showed:
- bge-m3 beats exact aliases (7 vs 2 correct of 23, same wrong). DECISION-06 is settled: keep the SIE matcher.
- All 6 wrong matches come from catalogue aliases that name a whole product family but point at one pack: "masala munch", "namkeen", "मसाला मंच नमकीन" → 150 g only. "choco wafer", "chocolate wafer", "चॉको वेफर" → 60 g only has the same flaw.

Proposed change:
1. Move family names out of single-SKU aliases into a family list. A family-name hit becomes AMBIGUOUS, with that family's packs as the options.
2. Relabel the dev/test messages whose label depended on those aliases (e.g. "25 cases of choco wafer" no longer names a size, so Daava must ask). Regenerate the manifest and record each relabel and its reason.
3. Re-run dev calibration. The test split and holdout-2 have been seen, so report any re-score on them as **post-hoc**. A clean re-measure needs a fresh blind set (holdout-3, same generator with new seeds).

Full numbers: `docs/evals/MATCHING_ABLATION.md` §3.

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
