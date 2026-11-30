# 08: December 5 Adaptation Protocol

Purpose: turn the official briefs into one committed plan in **about 4 hours**, without bias toward ideas we already like. A fresh Claude Code session can run this from `CLAUDE.md`. This protocol **supersedes the routing order** of `iteration_2/decision/02`, whose candidate map becomes an *input* in step 4, not the starting point.

## Inputs
- Official text (all statements, criteria, rules, resources).
- `09_TRACK_DECISION_FRAMEWORK.md` (capability modules), `03`/`02` (measured SIE evidence), `iteration_2/ideation/*` (prior candidates, read last).

## Step 0: Snapshot (15 min)
Create `research/december_5/`. Save raw text and screenshots under `raw/`. Record the time retrieved. Don't analyse yet.

## Step 1: Intake (45 min, all statements)
Fill `06_DECEMBER_5_PS_INTAKE_TEMPLATE.md` for **every** statement in both tracks. Note any hard rule that applies across statements (track lock, SIE minimum, LLM policy) in `research/december_5/GLOBAL_RULES.md`.

## Step 2: Requirement decomposition (30 min per shortlisted PS, max 4)
For each statement, list:
1. **Actor and trigger**: who starts the workflow, and with what input.
2. **Decisions** the agent must make, each with its inputs, output and failure cost.
3. **Actions** the agent takes (tools/APIs), each mock or real.
4. **Perception jobs**: retrieval, rerank, classify, extract, OCR, ASR, PII, guard. Map each to a module in `09` §B and its evidence level.
5. **Verification**: how a judge can check the output is right (deterministic check, ground truth, before/after).
6. **Data**: what is given, what we must synthesise, what is impossible to obtain in 7 days.
Write this into the traceability table (`07`) right away. Every row starts with status `todo`.

## Step 3: Candidate-agnostic ideation (45 min)
- For each shortlisted statement, generate **3 solution shapes from the decomposition alone**, before opening `iteration_2/ideation/`. Shapes differ in which decision the agent owns, not in UI.
- Only then open the prior candidates. A prior idea enters only if it maps to a decomposition row. Otherwise it stays out, however well it scored before.
- Cap: at most 8 shapes in total across all statements.

## Step 4: Hard-constraint elimination (20 min)
Drop a shape if **any** of these is true:
| Gate | Drop if |
|---|---|
| Official MUST | Any MUST row cannot be met |
| Data | Core data cannot be obtained or credibly synthesised in 2 days |
| SIE | Required SIE use is not a real job in the shape, i.e. bolted on |
| Evidence | Core perception job is at level U **and** cannot be tested by end of Day 1 |
| Language | Needs Hinglish speech/text quality that X1/X3 FAILED (see `02`) |
| Scope | Cannot reach a working core loop by Day 3 with the team's skills |
| Originality | Reproduces a cookbook recipe or a known competitor's core flow (see `iteration_2/competitors/`) |

## Step 5: Official-rubric scoring (30 min)
- Use **only the official criteria and weights**. If unweighted, weight them equally and say so. Do not import our iteration-2 weights.
- Score each surviving shape 1–5 per criterion. Every score needs a one-line reason that cites a decomposition row or a measured result.
- Put criteria (verbatim names, official weights or `null` for unweighted) and 1–5 scores with reasons into `research/december_5/scores.json`, then run `python3 research/pre_december_5/score_official.py research/december_5/scores.json`. It refuses missing reasons or partially weighted criteria, applies the 5% tie band and tie-breaks, and prints a ±10-weight sensitivity check. Worked example: `drill/scores.json`. (`iteration_2/ideation/score_iteration2.py` is hard-coded for iteration-2 candidates on a 1–10 scale; don't reuse it.)
- Tie rule: within 5% of the top score counts as a tie. Break ties by (a) more core jobs at evidence level E, (b) clearer judge-verifiable demo, (c) team skill fit.

## Step 6: Judge simulation (30 min)
For the top 2 shapes, write the 3-minute demo script, then attack it as 3 judges:
1. **Superlinked engineer**: Is SIE doing a real job? Is there a baseline comparison? Is cost and latency shown? Is anything a cookbook clone?
2. **Domain expert** (Indian SMB owner / staff engineer): Is the workflow real? Does it handle messy input such as Hinglish, bad photos or flaky CI?
3. **Product judge**: Who uses this tomorrow? Is the result visible in the first 30 seconds?
For each objection, either fix the design or record it as a known risk. Pick the shape with fewer unfixable objections.

## Step 7: Final architecture and plan (40 min)
- Map every requirement row to a starter-kit element (tool / perception job / verifier / approval gate / mock), as in `drill/DRILL_WORKBOOK.md` Step 7. Gaps become Day-1 tasks. See `starter_kit/PLUG_IN_THE_PS.md`.
Write `research/december_5/DECISION.md`:
- One-paragraph decision with the gates passed and failed, and the scores.
- Architecture: frontier planner (if allowed) + SIE perception modules + deterministic verifier + tools. Name every model and its job.
- Evaluation plan: datasets, metrics, and baseline for each SIE job (reuse `experiments/` harness patterns).
- Fill `10_SEVEN_DAY_EXECUTION_TEMPLATE.md`.
- Then, and only then, start the application repo.

## Guardrails during the protocol
- No code before Step 7 except throwaway checks of a U-level capability (≤ 30 minutes each, logged).
- Any SIE spend during the protocol follows `01` budget rules. Record the spend in `02`.
- If the official text changes later, rerun Steps 1, 4 and 5 for the affected statement only.
- If nothing survives Step 4, relax the softest gate first (Originality, then Scope), and write down that you did so.
