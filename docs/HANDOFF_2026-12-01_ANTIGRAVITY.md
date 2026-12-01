# Handoff to Antigravity (2026-12-01)

**From:** Claude Code session (DAAVA-001 … slice, eval, held-out sets)
**State:** commit `12170b6` on `main`, clean tree, `./scripts/check.sh` green.
**Supersedes:** `docs/ANTIGRAVITY_HANDOFF.md` (Session 1, 2026-11-30). That file is kept unchanged for history.

Start here, then read `CLAUDE.md`, `docs/implementation/NEXT_TASK.md` and `docs/implementation/IMPLEMENTATION_PROGRESS.md`.

---

## 1. What Daava is

A distributor trade-scheme claim agent (Infer-a-Thon 2026, **Track 1: Agentic Businesses in India**). A retailer sends a claim over WhatsApp as text, voice or a PDF, in English, Hinglish or Devanagari Hindi. Daava then:

1. reads the claim;
2. matches the messy product and party names to the catalogue, with a confidence score, or asks when it can't be sure;
3. checks the claim against the scheme circular and the ledger with a deterministic Decimal rules engine (R-101…R-106);
4. replies in the sender's language through a fail-closed reply guard;
5. holds anything that commits money for human approval.

Every value carries an evidence ref.

Official requirements are quoted verbatim in `docs/competition/OFFICIAL_PROBLEM_STATEMENTS.md`. Submission is due **2026-12-07**. The README must begin with the four mandatory lines (Workflow / Input / Action / Proof).

## 2. What is done (verified, offline gate green)

| Area | Tasks | Where |
|---|---|---|
| Repo hygiene, gate, secret scan | DAAVA-001…005 | `scripts/check.sh`, `scripts/secret_scan.py` |
| Domain models (money, evidence, scheme, ERP, claim, message) | 006–013 | `apps/daava/backend/models/` |
| Fixtures: catalogue, parties, ledger, circular PDF + truth JSON | 016–018 | `apps/daava/data/`, `scripts/make_fixtures.py` |
| 54 labelled messages (18 en / 18 hi-Latn / 18 hi-Deva) with a frozen dev/test split | 019 | `data/messages/`, `data/MANIFEST.json`, `scripts/make_messages.py`, `make_manifest.py` |
| SIE client, local only (`remote="forbid"`) plus FakeSIE | 021–023 | `backend/sie/client.py` |
| PDF ingestion and world loader | 024–025 | `backend/ingestion/` |
| Matcher (exact / BM25 / bge-m3 / +reranker; abstain; deterministic pack-size cue; shared family aliases) | 026–028, 030 | `backend/matching/` |
| Rules engine R-101…R-106, claim status | 032–035, 037 | `backend/rules/engine.py`, `docs/implementation/RULES_SPEC.md` |
| Reply guard, replies in en/hi-Latn/hi-Deva, dry-run outbox | 045, 047, 048 | `backend/messaging/` |
| Abstention calibration on dev only | 050–051 | `scripts/calibrate_abstention.py` |
| Matching ablation (test, holdout-2, holdout-3) | 052 | `evals/matching_ablation.py`, `docs/evals/MATCHING_ABLATION.md` |
| Pipeline, FastAPI app, Kapso webhook (HMAC, idempotency dedupe), approval endpoint | 057–061, 063 | `backend/engine/pipeline.py`, `backend/api/app.py` |
| Slim versions of 056 and 064 | 056, 064 | see IMPLEMENTATION_PROGRESS.md |
| Blind held-out sets written by local Ollama `gemma4:e2b`, labelled by hand | — | `data/holdout2/`, `data/holdout3/`, `scripts/make_holdout2.py` |
| Family-alias fix and relabel of 7 messages | — | `make_fixtures.py`, `make_messages.py`, `matcher.py` |

### Vertical slice (live local SIE, dry-run outbox)
Recorded in `apps/daava/evals/results/vertical_slice_20261201_024329.json`:

| Case | Result |
|---|---|
| 1 | ₹1,200 PENDING_APPROVAL |
| 2 | ₹525, Devanagari |
| 3 | Asks which pack, then ₹600 after the answer |
| 4 | ON_HOLD, ₹0 with ₹1,000 held (business rule) |
| 5 | ₹45,000, routed to SENIOR approval, then APPROVED |

A Kapso retry is deduplicated.

### Measured matching numbers
Small fictional sets; this is not a general accuracy claim. Source: `docs/evals/MATCHING_ABLATION.md`.

- **Holdout-3** (39 blind messages, 23 answerable, scored once after the fix; `matching_ablation_holdout3_20261201_113119.json`):

  | Mode | Correct | Wrong |
  |---|---|---|
  | exact | 0/23 | 0 |
  | BM25 | 5/23 | 2 |
  | bge-m3 | 5/23 | 0 |
  | +reranker | 5/23 | 0 |

  Abstain recall is 1.0 for every mode.
- **Holdout-2** (scored before the fix): bge-m3 got 7/23 with 6 wrong. All 6 wrong matches came from family aliases, which the fix addressed. The post-hoc rescore gives 0 wrong, but it is not a clean measurement.
- **Known weaknesses:**
  - Coverage is low: 5 of 23 answerable messages are matched; the rest lead to a question.
  - The reranker has no measured effect and costs about 250 ms.
  - Holdout-3 has the same writer and style as holdout-2, so the two are not independent samples.

## 3. Hard rules (do not break)

- **Zero spend.** No Anthropic API, no SIE Serverless, no paid service. Use self-hosted SIE on `127.0.0.1:8090` (`./start_sie_local.sh`) and local Ollama only.
- **SIE disk cache.** Never run sie-server with its disk cache on `~/.cache/huggingface`. Keep `SIE_DISK_CACHE_ENABLED=false` and `.sie-local/hf-cache`; on 2026-11-19 it deleted user models.
- **Commits.** No `Co-Authored-By` or AI attribution in commit messages or PRs, ever. Commit only per task or when the user asks.
- **Data.** Fictional data only (`lib/indian_ids.py` for fake IDs). No real people or businesses, no live WhatsApp sends (the outbox stays dry-run), and no real Kapso number.
- **Secrets.** Never print secrets. If one is found, report its path and type only.
- **Results.**
  - Do not fabricate or hard-code results.
  - Every metric needs the script and n that produced it.
  - Report failures honestly.
- **Held-out discipline.**
  - Tune on **dev** only.
  - `test`, `holdout2` and `holdout3` are locked behind `final_report=True` and are already used.
  - Any new tuning needs a **new** blind set (holdout-4) that is scored once.
- **Protected files.**
  - Do not modify `research/*.md` (iteration 1) or `research/iteration_2/`.
  - Preserve original documents: add new files, don't silently overwrite them.
- **Downloads** (models, packages not already present) need the user's approval.

## 4. Commands

```bash
./scripts/check.sh                                               # offline gate, must stay green (repo root)
./start_sie_local.sh                                             # local SIE on :8090
cd apps/daava && uv run python scripts/demo_vertical_slice.py    # 5-case slice, live local SIE
cd apps/daava && uv run pytest -m live_local -q                  # live local checks
cd apps/daava && uv run python scripts/calibrate_abstention.py   # dev-only calibration
cd apps/daava && uv run python evals/matching_ablation.py        # test split (see --help for holdout flags)
```

Watch out: `check.sh` piped through `tail` hides its exit code. Check `echo $?`, or run it without a pipe.

## 5. Where to start (in priority order for the Dec 7 submission)

1. **Mandatory demo coverage gaps.** Check each item against `OFFICIAL_PROBLEM_STATEMENTS.md`:
   - Three input formats: text and PDF work, and voice uses Kapso's transcript. Decide on a real local audio path (APPROVAL-D) or show voice via the Kapso transcript, and say so honestly.
   - Guard model: a deterministic guard stands in today (DECISION-02). The brief says "a guard model checks every message". Evaluate a free local option, or document the gap.
   - "State what already exists": name the closest product and say what Daava handles that it doesn't, with a cited source URL.
2. **README.** Add the four mandatory first lines, a quickstart and the measured numbers, each with its source file.
3. **Frontend or console** for the approval queue and the trace/evidence view. `apps/daava/frontend/src` exists; review it first.
4. **Matching coverage:** size words (bigger/bada/बड़ा/family vs smaller/chhota/छोटा) as a deterministic cue when exactly two packs remain. Tune on dev, then confirm on a new holdout-4. Decide whether to keep the reranker.
5. **DAAVA-015:** SQLite store plus an append-only audit log; claims are in memory today.
6. **Webhook:** move processing to a background task (Kapso retries at +0/+10/+40 s).
7. **DAAVA-014:** JSON Schemas for the structured output.
8. **Video and deck:** a recorded demo fallback is required. Follow `docs/DEMO_SCRIPT.md`; its numbers are planning targets, so replace them with measured ones.

Full backlog: `docs/implementation/TASK_BACKLOG.md`. Blockers and decisions: `docs/implementation/RISK_AND_BLOCKER_REGISTER.md`.

## 6. Open user actions

- Set `SIE_BASE_URL=http://127.0.0.1:8090` in `apps/daava/backend/.env`.
- Decide APPROVAL-D (local audio model download).
- Decide DECISION-01, 02, 04 and 05 in `RISK_AND_BLOCKER_REGISTER.md`.

## 7. Key docs

- `docs/implementation/IMPLEMENTATION_PROGRESS.md`: task-by-task log with evidence.
- `docs/implementation/NEXT_TASK.md`: the next task and the execution protocol.
- `docs/evals/MATCHING_ABLATION.md`: all matching results and their limits.
- `docs/implementation/RULES_SPEC.md` and `DEMO_CASES_SPEC.md`: rules and demo cases.
- `docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md`: official requirement → code status.
- `apps/daava/data/messages/README.md`: how the labels were made, and the relabel note.
