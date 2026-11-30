# Top 5 Deep Dive: Evidence Behind Every Score

Confidence: **H** high, **M** medium, **L** low. All five are within 5 points, so they are effectively tied (02).

## 1. N1 Milaan: two-party ledger reconciliation (78.5)
| Criterion | Score | Evidence | Conf | Assumption | Missing validation |
|---|---|---|---|---|---|
| Problem 8 | | Delayed payments are well documented (iteration-1 market/01). Tagaada lists "year-end balance confirmations" as a CA job; AI Accountant markets reconciliation as "the biggest headache" (vendor blog: https://aiaccountant.com/blog/ai-reconciliation-is-fixing-the-biggest-headache-in-indian-accounting) | M | Unexplained differences, not forgetting, block a meaningful share of collections | 3–5 interviews with accountants/CAs; count disputed balances in one real business |
| Originality 8 | | No product page found that explains counterparty differences with evidence (competitors/01, 03) | M | AI Accountant/Tally don't already do it | Trial AI Accountant; read Tally docs |
| Agentic 8 | | Hypothesis → evidence → arithmetic test → ask/request documents → re-plan on new input | H | — | — |
| SIE 8 | | 5 models each with a job (architectures); ablation planned | M | OCR on Indian statements works (X5) | X5, X6, X7 |
| Feasibility 7 | | Deterministic core; synthetic data easy to generate; Kapso optional | M | Statement variety manageable with gliner2 + rules | Day-1 parse test on 5 statement formats |
| Impact 9 | | Hard success criterion: balances converge, residual shown | H | — | — |
| UX 8 | | Single screen: two balances, a waterfall of explained differences, evidence drawer | M | — | Paper prototype |
| Reliability 8 | | No adjustment without arithmetic proof + evidence; residual never hidden | H | — | — |
| Ecosystem 6 | | Could become a cookbook `finance/` recipe ("reconcile a counterparty statement") | M | — | — |

## 2. E6 PII Leak Plumber (77.5)
| Criterion | Score | Evidence | Conf | Assumption | Missing validation |
|---|---|---|---|---|---|
| Problem 7 | | PII in logs is a common security finding (general industry knowledge, **not sourced here**); DPDP Act 2023 context | L-M | Teams want fixes, not only detection | Source a primary reference (OWASP logging guidance; DPDP rules) and ask 2 backend engineers |
| Originality 8 | | No reviewed tool combines runtime detection + source fix + re-run proof | L-M | Vendors' docs confirm the gap | Check Semgrep, Datadog SDS, Nightfall docs |
| Agentic 8 | | Locate → choose fix → patch → verify loop | H | — | — |
| SIE 9 | | `superlinked/pii-redact` is a first-class SIE model; detection is the core value | M | Recall on Indian identifiers ok (X8) | X8 |
| Feasibility 7 | | Demo app with seeded leaks; Python tooling | M | Code location works on a small repo | Prototype locate step on Day 2 |
| Impact 8 | | Before/after leak counts, tests green | H | — | — |
| UX 7 | | PR with a before/after table | M | — | — |
| Reliability 8 | | Deterministic re-run + re-scan | H | — | — |
| Ecosystem 7 | | Strong showcase of an SIE-native model; possible cookbook `security/` recipe | M | — | — |

## 3. E10 Recipe/README Drift Sentinel (75.5)
| Criterion | Score | Evidence | Conf | Assumption | Missing validation |
|---|---|---|---|---|---|
| Problem 6 | | Cookbook AGENTS.md explicitly asks contributors to report output drift | M | Drift happens often enough to matter | Run 5 recipes and look |
| Originality 8 | | Doc testers run snippets but don't judge prose claims about model output | M | — | — |
| Agentic 8 | | Run → compare → classify → fix → re-run | M | — | — |
| SIE 8 | | Extraction of claims, Decide, similarity | M | — | — |
| Feasibility 8 | | Cookbook is local, recipes run with `uv` + key | M | Credits suffice to run recipes | Budget check |
| Impact 7 | | PRs to a real repo | M | Drift exists | — |
| UX 6 · Rel 8 · Eco 9 | | Directly useful to Superlinked | M | — | — |

## 4. E9 Retrieval Model Migration (75.5)
| Criterion | Score | Evidence | Conf | Assumption | Missing validation |
|---|---|---|---|---|---|
| Problem 6 | | Model choice matters (catalogue spreads, e.g., nDCG 0.47–0.62 across Search models) | M | Teams would run migrations if safe | 2 search-engineer interviews |
| Originality 8 | | Measuring is common; executing the decision + shadow is not (hypothesis) | L-M | — | Check eval vendors |
| Agentic 7 | | Mostly a pipeline with decision points | M | — | — |
| SIE 10 | | Uses encode, score and generate across many catalogue models, which is SIE's core promise | H | — | — |
| Feasibility 7 | | Public datasets (e.g., MTEB subsets) are available | M | — | — |
| Impact 7 · UX 6 · Rel 8 · Eco 9 | | Reference app for "how to choose an SIE model" | M | — | — |

## 5. E2 Flake Fixer with proof (73.5)
| Criterion | Score | Evidence | Conf | Assumption | Missing validation |
|---|---|---|---|---|---|
| Problem 8 | | Whole product category exists (Trunk, BuildPulse) | H | — | — |
| Originality 6 | | Vendors claim fixing (competitors/02) | M | Proof-by-stress is distinctive enough | Read vendor docs |
| Agentic 9 | | Experiment design is genuine reasoning | H | — | — |
| SIE 7 | | Supporting role (classification, retrieval) | M | — | — |
| Feasibility 6 | | Needs realistic flaky tests; stress runs take time | M | Small suite runs 200× in <2 min | Prototype |
| Impact 9 · UX 7 · Rel 8 · Eco 6 | | Statistical proof is crisp | H | — | — |

## Just outside (tied band): H1 Sauda, N2 Scheme claims, E1 Bisect Hunter (73.0)
- **H1 Sauda** is the strongest *pitch* in Track 1 if Hinglish works (X1/X3); it is conditional.
- **N2** has the highest originality but the weakest data access.
- **E1** is very reliable, but SIE plays a small role.
