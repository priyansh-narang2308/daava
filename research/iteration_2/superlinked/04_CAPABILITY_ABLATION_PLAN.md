# Capability Ablation Plan

Goal: show judges *why* each SIE capability is in the system, with numbers. Every row below is a **planned** measurement; there are no results yet. Run it on Day 3–5 on the chosen candidate's gold set.

## Four configurations per candidate
| Config | Description |
|---|---|
| B0 Baseline without SIE | Rules/regex + exact matching only (no ML), or "human does it" with time estimated by the team doing it once on the gold set |
| B1 Single frontier model | Claude reads the raw inputs (redacted where needed) and produces the output in one or a few prompts |
| B2 Single SIE call | One embeddings call for retrieval plus Claude (the "wrapper" the organizers warn against) |
| B3 Proposed | Full SIE pipeline + agent + deterministic verifier |

## Metrics (same for all configs)
Task accuracy on the gold set · abstain/ask rate · false-action rate (wrong adjustment accepted / wrong patch merged) · p50/p95 latency per task · cost per task (catalogue prices + Claude tokens) · personal data sent to the frontier model (count of PII tokens; target 0) · run-to-run variance across 3 runs.

## Per-capability justification tests (leave-one-out on B3)
### N1 Milaan
| Capability | Removed → replaced by | Hypothesis it must beat | Keep if |
|---|---|---|---|
| OCR (LightOnOCR-3 / GLM-OCR) | Claude vision on the statement | Same field accuracy at lower cost; no raw document to frontier | Field accuracy within 3 pts and cost lower |
| gliner2 schema rows | Regex table parser | Handles irregular statements (merged cells, Hindi headers) | +10 pts row-parse accuracy |
| Decide (difference type) | Claude classification | Cheaper, faster, calibrated abstain | Accuracy within 5 pts at ≥10× lower cost |
| bge-m3 + reranker (evidence) | Keyword search | Finds evidence for TDS / credit note / rate-difference hypotheses | +10 pts evidence recall@3 |
| pii-redact | None | No phone/UPI/PAN reaches Claude | PII leakage to frontier = 0 |
| Agent loop | Matcher only (no hypotheses) | Explains more unmatched rows | Residual unexplained amount down ≥50% |

### E6 PII Leak Plumber
| Capability | Removed → replaced by | Keep if |
|---|---|---|
| pii-redact + gliner_multi_pii | Regex + checksum only | Recall on names/addresses/free-text PII +15 pts with FP ≤ 10% |
| Decide (real leak vs masked/test) | Report every detection | Precision +20 pts |
| Embedding + reranker (code location) | grep for log message string | Locates dynamic/templated log lines grep misses (count them) |
| Agent | Rule "mask every field" | Fewer broken tests / over-masking, measured on the fixture suite |

### E2 Flake Fixer · E9 Model Migration · E10 Drift Sentinel
- E2: Decide root-cause class vs Claude-only class; retrieval of past fixes vs none. Main metric: **fix success under 200× stress**.
- E9: SIE reranker-labelled judgements vs Claude-only judgements on a 100-pair human-labelled subset (agreement %). Show that the migration decision is the same with a 10× cheaper labeller.
- E10: Decide drift class vs Claude-only; how many cookbook READMEs actually drift (count, reported honestly even if zero).

## Rules for honesty
- Report B1 even if it wins on accuracy. The pitch then becomes cost, privacy and latency, stated plainly.
- Publish misses (rows the system got wrong) next to the summary.
- No metric is claimed in the demo unless it appears in a results file produced by a run.
