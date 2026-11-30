# Mock Dec 5 drill: report (2026-11-19)

**Input:** a fictional brief we wrote (`raw/MOCK_BRIEF.md`): 3 statements and an invented rubric.
**Output:** `DRILL_WORKBOOK.md` (Steps 0–7), `scores.json` → `scores_output.md`, and two starter-kit additions.

## Timing (honest)
Claude ran Steps 0–7 in about 3–4 minutes of wall-clock time (13:40–13:43 IST, by `date` stamps, while models downloaded in the background). **This does not predict team time.** On Dec 5, real reading, discussion and organizer Q&A dominate. Protocol `08` still budgets about 4 hours, and that budget stays.

## What held up
- **Candidate-agnostic ideation worked:** a prior idea (thread reconstruction) entered only through a decomposition row (D1).
- **Hard gates removed 4 of 8 shapes**, with one-line reasons tied to evidence (Data, Originality).
- **The scorer showed a real tie.** A2 scored 80.0 and C1 79.0, and the tie-breaks were all equal. Judge simulation decided it on *evidence* (C1's jobs can be measured locally today; A2's voice job needs recordings). That is the protocol working as intended.

## Friction found → fixed now
| # | Friction | Fix |
|---|---|---|
| F1 | Step 5 said to copy `score_iteration2.py`, but it is hard-coded for iteration-2 candidates on a 1–10 scale, so editing it under time pressure invites mistakes | New `score_official.py`: JSON input, 1–5 scores, refuses missing reasons or partial weights, tie band and tie-breaks, ±10 sensitivity. `08` updated. |
| F2 | I scored shapes before eliminating them (A3, C2 got scored) | Re-ran after Step 4. The workbook now orders elimination before scoring explicitly. Watch for this on the day. |
| F3 | Kit had no way to group related items (alerts, duplicate tickets, thread messages) | `kit/retrieval.cluster()` + `kit/evals.pairwise_f1()`, with tests |
| F4 | Kit had no human-approval gate, a likely MUST in agentic-business briefs ("approval before any order is sent") | `kit/approvals.ApprovalGate`, with a test for no double execution |
| F5 | Step 7 had no explicit "map each requirement row to a kit element" | Added to `08` Step 7 |

## Still weak (needs people, not code)
- Evidence gate on voice: any Hinglish-voice shape stays **conditional** until teammates record the 30 consented prompts (`experiments/data/speech/RECORDING_PROTOCOL.md`).
- Judge simulation is only as good as our domain knowledge. One teammate should play the domain expert role for real.
- Run the drill once more **with the team**, on a different fictional brief, before Dec 5, and time it.
