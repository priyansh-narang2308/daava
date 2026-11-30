# 10: Seven-Day Execution Template

Fill in on Dec 5 after `08` Step 7. Day 1 = Dec 5. The submission deadline must be taken from the official text and written here: `____`. Demo format: `____`.

| Day | Goal (exit criterion) | Build | Evaluate | Cut if behind |
|---|---|---|---|---|
| 1 (Dec 5) | Decision written; repo skeleton; SIE models used by the design answer on Serverless | Protocol `08`; repo; SIE wrapper copied from the experiments pattern | Run any untested core job on 10 examples | — |
| 2 | Data ready; core perception path runs end-to-end on data | Synthetic/mock data generators; ingestion | Baseline metrics (deterministic) | Extra input formats |
| 3 | **Core loop works** (input → decision → action → verified output) | Planner + tools + verifier | Per-job metrics vs baseline | Secondary features |
| 4 | Second scenario + failure handling | Edge cases from the traceability table | Ablation: remove each SIE model, measure the drop | Nice-to-have UI |
| 5 | Demo path polished; every MUST row `verified` | UI shell; logging of cost and latency | Full evaluation run; record numbers | Stretch modules |
| 6 | Freeze features; video and docs | README with reproducible commands; deck | Dry-run demo twice; fix crashes only | Anything new |
| 7 | Submit early | Final checks against `07` | Re-run evaluation once on the final commit | — |

## Daily ritual
- Morning (15 min): update `07`, choose the day's cut line.
- Evening (15 min): commit, record SIE spend from `credits_debited` against the budget, write 3 lines in `research/december_5/LOG.md`.

## Roles (fill in)
| Person | Owns |
|---|---|
| | Planner / agent loop |
| | SIE perception + evaluation |
| | Data + domain realism |
| | Demo, UI, video |

## Non-negotiables
- No claimed metric without a script that reproduces it and the dataset size next to it.
- Keep a recorded demo as a fallback in case of live cold starts or network failure.
- Stop adding features at the end of Day 5.
