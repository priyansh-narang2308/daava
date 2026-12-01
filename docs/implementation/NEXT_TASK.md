# Next task

> **Handoff 2026-12-01:** work moves to Antigravity. Start with [docs/HANDOFF_2026-12-01_ANTIGRAVITY.md](../HANDOFF_2026-12-01_ANTIGRAVITY.md).

**Raise matching coverage without adding wrong matches.** Waiting for "go" (or pick another task below).

Where it stands (docs/evals/MATCHING_ABLATION.md §4):
- On blind holdout-3, bge-m3 makes 0 wrong matches and asks on every must-ask message. But it matches only 5 of 23 answerable messages. Most "bigger / smaller / family pack" wording leads to a question.
- The reranker showed no effect after the family fix and costs about 250 ms per message.

Candidate work (tune on dev only, then confirm on a NEW blind set, holdout-4):
1. Extend the deterministic size cue to size words: bigger/larger/bada/बड़ा/family vs smaller/chhota/छोटा. It applies only when the family is already settled and exactly two packs remain.
2. Re-check the min_sim corner. Dev has no paraphrase failures left to learn from, so add paraphrase-style messages to dev first.
3. Decide on the reranker: keep it for safety, or drop it to save about 250 ms.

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
