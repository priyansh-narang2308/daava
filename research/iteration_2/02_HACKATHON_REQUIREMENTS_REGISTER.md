# Hackathon Requirements Register (iteration 2)

Re-checked 2026-11-17 against https://luma.com/f7ef30j2 (page text re-fetched today). No new organizer announcement was found on the page. **The WhatsApp group was not accessed**, so any announcements there are unknown to us.

## A. Confirmed official requirements (organizer text)
| ID | Requirement | Exact basis |
|---|---|---|
| C1 | Two tracks: "Agentic Businesses in India", "Agentic Engineering" | Luma |
| C2 | 7-day build; problem briefs, expected agent capabilities, detailed requirements, resources and **evaluation criteria** released Dec 5, 2026 | Luma |
| C3 | Mock APIs and sample datasets allowed; live business-system integration not required | "You can use mock APIs and sample datasets where necessary." |
| C4 | "Focus on the agent… its capabilities, reasoning, and ability to solve the given problem" | Luma (guidance; weight unknown) |
| C5 | "Build beyond basic LLM wrappers" | Luma |
| C6 | Track 2: combine frontier LLMs (planning/reasoning) with SIE for supporting capabilities: retrieval, reranking, classification, information extraction, guardrails | Luma |
| C7 | Do not reproduce a cookbook project; improve and build something original | Luma |
| C8 | ₹1.5 lakh+ prize pool; virtual event; teams 1–4 (per iteration-1 R6) | Luma |

## B. Preliminary track descriptions (subject to change Dec 5)
- **Track 1**: "relationship-driven deals, credit terms, WhatsApp and phone-based follow-ups, multilingual documents, and workflows that are often handled manually"; agents that "make useful decisions, and help get things done."
- **Track 2**: "coding, testing, SRE, migrations, and other software engineering workflows."

## C. Research-based hypotheses (ours; not rules)
| ID | Hypothesis | Basis | Confidence |
|---|---|---|---|
| H1 | SIE use is expected in Track 1 too | Geek Room page wording (iteration-1 R12) | Medium-high |
| H2 | Superlinked engineers will judge or mentor | Co-organizer; "technical experts" | Medium |
| H3 | Judges know the cookbook, including `why_sie/` | Cookbook recommended explicitly | Medium |
| H4 | Many entries will be WhatsApp bots, RAG chatbots and CI/SRE agents | 304 registrants; preview keywords invite them | Medium |
| H5 | Measured, honest SIE numbers (latency, cost, misses) will be rewarded | Cookbook culture: "report the difference; do not tune rules to hide it" (AGENTS.md) | Medium |
| H6 | A demo on mock data is acceptable, but realism matters | C3 + "real business workflows" | Medium |

## D. Unknowns
Evaluation criteria and weights · submission artefacts (repo / video / deck / URL) · demo length and format on Dec 12 · whether frontier LLM APIs are allowed in Track 1 · whether non-SIE models (e.g., Sarvam ASR) are allowed · SIE credits for participants beyond the public $20 (+$500 by application) · per-track prize split · whether a team may enter both tracks · IP/licensing · time zone of deadlines.

## E. Questions for organizers (send now via WhatsApp group / mentors)
1. Is SIE use required in Track 1, and is there a minimum (e.g., "more than one embeddings call", as in Track 2)?
2. Are frontier LLM APIs (Claude/GPT) allowed in both tracks? Are non-SIE models (ASR, OCR) allowed if SIE is used meaningfully elsewhere?
3. Will participants get SIE credits beyond the public $20? Is the "inference grant" form the right route?
4. Submission artefacts, demo length, and is a deployed URL required?
5. Must we pick one of the published problem statements, or may we propose our own within a track?
6. Is a WhatsApp integration (e.g., via a BSP like Kapso) welcome, or is it neutral to judges?
7. Can one team submit to both tracks?

## F. Rapid-response readiness (for Dec 5)
- Paste each official statement verbatim into a new section of this file, then run decision/02 here.
- Pre-built assets that survive any statement: SIE client wrapper with telemetry (`served_by`, latency, cost), synthetic-data generators, evaluation harness, demo UI shell. These are generic; no product code before Dec 5 (our own rule).
