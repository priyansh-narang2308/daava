# Track 2 — Agentic Engineering Problems

Accessed 2026-11-17. Organizer preview: coding, testing, SRE, migrations; frontier LLM plans, SIE supplies retrieval, reranking, classification, extraction, guardrails; "every project should use SIE for at least one supporting capability, rather than relying only on a single embeddings call."

| Problem | Evidence | Who's already there | AI-shaped? | SIE role | Verdict |
|---|---|---|---|---|---|
| **CI failure triage** (flaky vs infra vs real regression; find culprit commit; fix & verify) | Flaky tests ≥2.5% of dev time (Leinen et al., ICST 2024, via getpanto/mendral summaries) [B]; Google reported most pass→fail transitions are flaky (via same summaries) [B]; Atlassian ~150k dev hours/yr on flaky tests (cited in cloudbees blog) [C] | Trunk, BuildPulse, Datadog CI Visibility (flaky detection), GitHub Copilot (fix suggestions) | Yes: classify, retrieve history, rank commits, act, verify by rerun | Decide classifier, embeddings of failure signatures, rerank commits, NER for test/file names, redaction | **Primary Track 2** |
| SRE incident agent (alert → runbook → mitigation) | Large market | Traversal, Resolve.ai, Cleric, NeuBird, Rootly (traversal/rootly/neubird blogs) [C]; cookbook sre/* | Yes | strong | Reject: crowded + cookbook overlap |
| Dependency upgrade / migration agent | JPMorgan multi-agent upgrade paper arXiv 2510.03480 [A-ish]; codemods | Dependabot, Renovate, Moderne, Copilot; hackathon clones on lablab (upgrade-copilot, upgradeguard) | Yes | Changelog retrieval, breaking-change extraction | Alternative (crowded) |
| Security alert autofix | GitHub agentic Autofix GA 2026-10-15 (github.blog changelog) [A] | GitHub | Yes | — | Reject (incumbent shipped it) |
| PR change-risk / blast-radius | Little hard data | LinearB, some code-review bots | Yes | Retrieval over incidents+ownership, rerank | Alternative |
| Test-gap / test generation | Many tools (Diffblue, Qodo) | crowded | Partly | weak | Reject |
| Log anomaly investigation | — | cookbook flag_unusual_logs | Yes | — | Reject (overlap) |

Key insight: Track 2 is crowded by funded companies; differentiation must come from a *narrow, verifiable loop* (CI re-run proves the diagnosis) and from showing SIE doing cheap, high-volume classification that would be expensive with a frontier LLM.
