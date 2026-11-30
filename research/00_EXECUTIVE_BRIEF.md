# Executive Brief — Infer-a-Thon 2026 Research Package

Prepared 2026-11-17, before the official problem statements (Dec 5). **Research only; no code written.**

## Bottom line
- **Provisional #1: Track 1, "Hisaab"**: an agent that reconstructs what a buyer actually owes a small Indian supplier. It reads WhatsApp chats, Hinglish voice notes, challan/invoice photos and the ledger, reconciles contradictions with evidence, asks the owner when unsure, and drafts relationship-aware follow-ups for approval. Score 83.5/100 on our (unofficial) framework.
- **Backup: Track 2, "CI Failure Detective"**: cheap SIE triage of red builds (flaky / infra / dependency / regression), culprit-commit ranking, cascade fix, verified by re-run. Score 80.5.
- **Deciding risk**: whether SIE's models handle Hinglish speech and romanized-Hindi text well enough. Run a test before Dec 5. If it fails, switch to the backup.

## Confidence
Medium. Strong on organizer intent, SIE capabilities and cookbook gaps. Weak on Indic model quality (untested), user validation (no interviews) and official criteria (not released).

## Where things are
| Folder | Contents |
|---|---|
| `01_HACKATHON_INTELLIGENCE.md`, `02_RULES_AND_UNCERTAINTIES.md` | Event facts, organizer signals, rules register, Dec 5 checklist |
| `superlinked/01–11` | SIE architecture, doc coverage (82 pages), encode/score/extract/generate, model matrix, SDK, deployment, evals, quick reference |
| `cookbook/01–04` | 50-recipe inventory and analysis, 14 architectural patterns, overlap matrix |
| `market/01–04` | India problems (graded evidence), engineering problems, competitors, sources |
| `ideation/01–05` | 32 ideas, top-10, judge simulation, weighted ranking + sensitivity, demo scripts |
| `decision/01–04` | Final recommendation + architecture + 7-day plan, Track 2 alternative, Dec 5 pivot playbook, open questions |
| `_sources/` | Raw docs dump, event pages, cookbook and SIE clones (read-only) |

## Five things that matter most
1. Organizers want **agents, not wrappers**, with **SIE used meaningfully** and **originality vs the cookbook**.
2. The cookbook (50 recipes, Oct 31–Nov 16 2026) has **no India, Hindi, WhatsApp, credit-terms or CI-failure recipe**.
3. SIE's extract primitive (ASR, OCR, typed decisions, schema extraction, PII, guard) is where small models give an agent real perception cheaply.
4. Indian MSMEs are owed ₹7.34–8.1 lakh crore in delayed payments (two differently-measured sources), and the terms behind them live in conversations.
5. Serverless cold starts (median 85 s) and unknown free credits are operational risks. Pre-warm and add a record/replay cache.
