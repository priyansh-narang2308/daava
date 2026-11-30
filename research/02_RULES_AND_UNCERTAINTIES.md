# Rules & Uncertainty Register

Source of truth until Dec 5: Luma page https://luma.com/f7ef30j2 (parsed text saved at `_sources/event/luma_description.txt`) and https://geekroom.co.in/event/infer-a-thon, both accessed 2026-11-17.

Labels: **CONFIRMED** (stated by organizers) · **PREVIEW** (stated but explicitly provisional) · **INTERPRETATION** (our reading) · **HYPOTHESIS** (our guess, testable) · **UNKNOWN**.

| # | Item | Status | Exact basis / note |
|---|---|---|---|
| R1 | Two tracks: "Agentic Businesses in India" and "Agentic Engineering" | CONFIRMED | Luma |
| R2 | Track descriptions | **PREVIEW** | "These are early track previews, not the final problem statements." |
| R3 | Problem briefs, expected capabilities, requirements, resources, **evaluation criteria** released Dec 5, 2026 | CONFIRMED | Luma |
| R4 | Timeline: Dec 5 start → Dec 5–11 build → Dec 12 mentoring & evaluation → Dec 14–15 finalists (top 5 per track) → Dec 20 finals | CONFIRMED | Luma |
| R5 | One winning team per track; ₹1.5 lakh+ pool | CONFIRMED | Split per track **UNKNOWN** |
| R6 | Team size 1–4; each member registers individually on Luma with identical team name; one team lead | CONFIRMED | Luma |
| R7 | Open worldwide, no eligibility restrictions | CONFIRMED | "Participants from anywhere in the world are welcome" |
| R8 | Mock APIs and sample datasets allowed; no live integrations needed | CONFIRMED | "You can use mock APIs and sample datasets where necessary." |
| R9 | Agent quality matters ("Focus on the agent") | CONFIRMED (guidance, not a weighted criterion) | Luma |
| R10 | "Build beyond basic LLM wrappers" | CONFIRMED guidance | Luma |
| R11 | **Track 2** projects should use SIE for at least one supporting capability, not only a single embeddings call | CONFIRMED for Track 2 | Luma wording names only the Agentic Engineering track |
| R12 | Track 1 must use SIE | **INTERPRETATION** (likely) | Geek Room page says build "using small open models and Superlinked's Inference Engine (SIE)"; Luma states the rule only for Track 2. Assume SIE expected in both. |
| R13 | Frontier LLMs allowed | CONFIRMED for Track 2 ("Combine frontier LLMs for planning and reasoning with … SIE"); **UNKNOWN** for Track 1 | Ask organizers |
| R14 | Originality: don't reproduce cookbook projects | CONFIRMED | "Take inspiration … but don't simply reproduce an existing project." |
| R15 | Functional build required, not an idea or prompt collection | CONFIRMED | "Build something functional." |
| R16 | Judging criteria/weights | **UNKNOWN** | Our framework in ideation/04 is **ours** |
| R17 | Submission format (repo / video / deck / deployed URL), demo length | UNKNOWN | — |
| R18 | Can a team enter both tracks? | UNKNOWN (assume no) | — |
| R19 | Online event | INTERPRETATION | Global participation, no venue; Luma `location_type: unknown` |
| R20 | Registration deadline Dec 5 | INTERPRETATION | From Luma registration panel at access time; re-check |
| R21 | Mentors/judges include Superlinked engineers | HYPOTHESIS | "Evaluation and feedback from technical experts"; co-organizer |
| R22 | Judges know the cookbook well | HYPOTHESIS | Cookbook recommended explicitly; authored Oct 31–Nov 16 |
| R23 | IP ownership / licensing of submissions | UNKNOWN | — |
| R24 | SIE free credit amount for participants | UNKNOWN | Site says "no credit card required" |

## Re-check on Dec 5 (checklist)
- [ ] Final problem statements per track; are we required to choose one?
- [ ] Evaluation criteria + weights → re-run ideation/04 with them
- [ ] SIE usage rules for Track 1
- [ ] Allowed external models/APIs (Claude? non-SIE ASR?)
- [ ] Provided datasets/resources (might replace our synthetic data)
- [ ] Submission artefacts & deadline time zone (IST?)
- [ ] Demo/evaluation format on Dec 12
- [ ] SIE credits for participants
- [ ] Prize split; both-track rule
