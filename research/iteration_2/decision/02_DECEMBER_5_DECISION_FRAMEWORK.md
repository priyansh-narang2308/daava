# December 5 Decision Framework

Replaces the routing table in iteration-1 `decision/03`; the timing (decide within ~3 hours) is unchanged.

## Step 1 (30 min): capture the official text
Paste every official statement, requirement and criterion verbatim into `02_HACKATHON_REQUIREMENTS_REGISTER.md` §G (new). Mark each as a hard requirement (must) or scored criterion (weight).

## Step 2 (20 min): hard filters
A candidate is out if it violates any hard requirement, for example: must pick a listed statement, mandatory datasets, banned external APIs, required SIE usage pattern, required deliverables.

## Step 3 (30 min): map statements to candidates
| If the official brief emphasises… | Track 1 pick | Track 2 pick |
|---|---|---|
| Credit terms, receivables, disputes, reconciliation, accounting, CA workflows | **N1 Milaan** | — |
| Conversations, WhatsApp, voice, multilingual follow-ups | **H1 Sauda** if X1/X3 passed; else N1 with WhatsApp document exchange | — |
| Distribution, FMCG/pharma, schemes, trade promotions | N2 Scheme claims | — |
| Procurement, suppliers, quotes | N4 Quote normalizer (reuse N1 core) | — |
| Security, compliance, privacy, guardrails | — | **E6 PII Leak Plumber** |
| Testing, CI, flaky tests | — | E2 Flake Fixer (not CI Detective) |
| Retrieval, RAG, search, model selection, migrations of AI systems | — | **E9 Model Migration** |
| Migrations (code/DB) | — | E3 Safe Migration Rewriter (low SIE) or E9 |
| SRE / incidents / debugging | — | E1 Bisect Hunter; avoid cookbook runbook clones |
| Documentation, developer experience, open source | — | E10 Drift Sentinel |
| A problem none of ours fits | Re-run ideation on the official statement using the architecture patterns in `superlinked/03` | same |

## Step 4 (30 min): re-score with official weights
Edit `ideation/score_iteration2.py`: replace `W` with the official criteria (map each official criterion onto ours or add new ones), re-score the mapped candidates, and keep the <5-point tie rule. On a tie, prefer (a) the candidate whose X-experiments passed, then (b) the one with the stronger single "verifiable outcome" moment.

## Step 5 (90 min, parallel): feasibility gates
| Gate | Applies to | Pass condition |
|---|---|---|
| SIE key + credits visible; target models answer on Serverless | All | Each planned model returns once (X0) |
| X5 OCR + X4 schema on 5 statement formats | N1 | Key-field accuracy meets thresholds in superlinked/02 |
| X1 + X3 Hinglish | H1 | Numeric accuracy ≥ 85%, decision accuracy-when-confident ≥ 80% |
| X8 PII recall on Indian identifiers | E6 | ≥ 95% recall with regex+checksum layer; ≥ 90% from SIE alone on free-text PII |
| Frontier LLM allowed? | All | If not: planner on `Qwen/Qwen3.8-27B-FP8` or `zai-org/GLM-5.3-Flash` tool calling with our own argument validation |
| Kapso sandbox works from two team phones | N1 (optional) | Round-trip message with a media file |

## Step 6: commit
Write a one-paragraph decision with reasons and the failed or passed gates. Don't reopen it after Day 1 unless a gate fails.

## Team-composition override
If the team has no Hindi speaker, demote H1 and N2. If it has no backend/security engineer, demote E6. Skills beat scores.
