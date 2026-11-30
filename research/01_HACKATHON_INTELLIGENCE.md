# Hackathon Intelligence

Accessed 2026-11-17. Sources: Luma https://luma.com/f7ef30j2, Geek Room https://geekroom.co.in/event/infer-a-thon, Superlinked site/docs/cookbook/repo (see market/04).

## Facts
- **Organizers**: Geek Room (developer community; it describes itself as 150,000+ developers, 400+ colleges, 20+ chapters, 25+ hackathons) × Superlinked (maker of SIE).
- **Registered**: 202 on Luma at access time.
- **Format**: 7-day online build, Dec 5–11, 2026; evaluation Dec 12; 10 finalists (5 per track) Dec 14–15; finals Dec 20; one winner per track; ₹1.5 lakh+ pool.
- **Audience targeted**: working professionals and interns are "particularly encouraged". Judges will likely reward real-world workflow realism over academic novelty (interpretation).
- **Resources promised**: SIE access, docs, mentorship, problem statements, feedback from technical experts.

## What the organizers are signalling (interpretation of their own words)
| Signal | Their words | What it implies for us |
|---|---|---|
| Agents, not apps | "Focus on the agent… its capabilities, reasoning, and ability to solve the given problem" | Visible reasoning trace, tools, decisions, re-planning |
| Not wrappers | "Build beyond basic LLM wrappers" | Small models do real work; deterministic verification |
| SIE meaningfully | "rather than relying only on a single embeddings call" | Use several primitives (extract, score, encode, generate) with a reason for each |
| Original | "The cookbook is a starting point, not a list of projects to copy" | Avoid cookbook look-alikes; credit borrowed patterns |
| Functional | "demonstrating what your agent can actually accomplish" | Working end-to-end demo + metrics |
| Track 1 realism | "relationship-driven deals, credit terms, WhatsApp and phone-based follow-ups, multilingual documents, … handled manually" | India-specific messiness is the point; generic CRM bots will look weak |
| Track 2 architecture | "frontier LLMs for planning… SIE for retrieval, reranking, classification, information extraction, and guardrails" | Exactly the three-layer split we recommend |

## Superlinked's motives (hypothesis)
SIE is new (v0.11.1 on 2026-11-12) and the cookbook was written in the two weeks before the event. Superlinked likely wants (a) showcase projects proving small models + SIE beat "LLM for everything" on cost and privacy, (b) feedback on models and docs, (c) community adoption. A submission that measures SIE honestly, uses many primitives, and shows cost per task advances those motives.

## Competitive field (hypothesis)
~200 registrants, many students from Geek Room's college network plus professionals. Expect many RAG chatbots, WhatsApp bots and SRE runbook agents. India-specific, multilingual, evidence-anchored agents should stand out in Track 1.

## Key dates for us
| Date | Action |
|---|---|
| Now → Dec 4 | Language test with SIE, user conversations, team formation, register (identical team name) |
| Dec 5 | Pivot playbook (decision/03) |
| Dec 11 | Submit |
| Dec 12 | Evaluation; demo rehearsed |
| Dec 20 | Finals |
