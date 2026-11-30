# Top 10 — Deep Dive

Ranks from `04_WEIGHTED_RANKING.md` (our framework). 2026-11-17.

## 1. T1-01 Hisaab — 83.5
- **Core claim**: the money a small business is owed is fuzzy because the agreement lives in conversations. An agent that reads those conversations (text, voice, photos) can work out what is actually owed, what's disputed and why, and how to ask for it without damaging the relationship.
- **Why it wins on agent depth**: it handles contradictory evidence, asks questions, plans actions and re-plans when promises break. The final balance can be checked by code.
- **Why SIE is structural**: every message goes through 3–5 small models (ASR/OCR → Decide → schema → link → redact) at ~₹0.0x each. Doing that with a frontier LLM would cost 10–100× more and would leak PII.
- **Hard parts**: Hinglish ASR/NER quality; linking vague references ("pichla maal") to invoices; synthetic data that feels real.
- **MVP cut**: one supplier, 3 buyers, ~300 messages, 15 voice notes, 10 documents; ledger view + evidence drawer + follow-up drafts + promise tracker.
- **Kill criteria**: Whisper numeric-entity accuracy on our Hinglish clips < 70%, or Decide accuracy-when-not-abstaining < 75% after windowing and a 100-row fine-tune.

## 2. T2-01 CI Failure Detective — 80.5
- **Core claim**: most red builds don't need a frontier LLM. Cheap SIE triage sorts flaky, infra, dependency and regression failures. The expensive agent runs only on real regressions, and every diagnosis is confirmed by a re-run.
- **Hard parts**: realistic seeded repo + history; making it look like more than a toy.
- **MVP cut**: one Python repo, 4 seeded failure classes, 200 synthetic historical runs, GitHub Action or local CLI + PR-comment mock.
- **Kill criteria**: none technical; the strategic risk is a crowded market and a "seen it" reaction.

## 3. T1-02 ITC Chaser — 70.5
Good evidence and fully feasible, but mostly deterministic matching. It works best as an "ITC at risk" module inside Hisaab: the same supplier relationship, the other direction.

## 4. T1-03 Freight POD disputes — 66.5
Rich multimodal agent, but the evidence for the problem is vendor-only and it overlaps check_delivery_against_po. Pivot target if the Dec 5 statements centre on logistics.

## 5. T2-02 Blast Radius — 66.5
Original, but its value is hard to verify in a demo. Pivot target if Track 2 statements centre on code review/change management.

## 6. T2-06 Postmortem-to-Test — 66.5
Original and verifiable (the test fails before the fix and passes after), but it needs realistic incidents. Could be a module of CI Detective ("prevent recurrence").

## 7. T1-04 Bolke Order — 66.0
Crowded space. Its voice-order pipeline reuses Hisaab's ingestion, so it doubles as a pivot target for "order management" statements.

## 8. T2-05 Flake quarantine — 66.0
A subset of CI Detective.

## 9. T1-07 Dalal deal memory — 65.0
A novel niche with weak evidence. Same engine as Hisaab, so it's a vertical pivot if the statements mention brokers or agri/textile trade.

## 10. T1-10 Arhtiya mandi ledger — 65.0
Same engine; it fails if handwritten-Hindi OCR is poor. Vertical pivot for agri statements.

**Pattern**: 5 of the top 10 Track 1 ideas share one engine (multilingual evidence → typed facts → reconcile → act with approval). That makes Hisaab a good primary choice: if the Dec 5 statements point somewhere nearby, we can pivot by swapping the vertical without rebuilding the engine.
