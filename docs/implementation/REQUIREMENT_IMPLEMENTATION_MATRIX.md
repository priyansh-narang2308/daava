# Requirement → implementation matrix

- **Status as of 2026-11-30, commit `9d28fb4`.**
- **Source text:** `docs/competition/OFFICIAL_PROBLEM_STATEMENTS.md`, Track 1.
- **Numbering:** REQ-01…REQ-13 is our split [ours] of the 9 official mandatory items. It follows `docs/REQUIREMENTS_TRACEABILITY.md`.
- **Demo bullets:** D1–D6 are the 6 official demonstration bullets.

Status values:
- **Not started**: no code.
- **Partial**: some code, no proof.
- **Done (E)**: code, a test, and an executed result.

I quote the official wording exactly. Anything marked [ours] is our interpretation.

## Mandatory requirements

| ID | Official text (verbatim, Track 1) | Our interpretation [ours] | Existing code | Status | Tasks | Proof required |
|---|---|---|---|---|---|---|
| REQ-01 | "Use Superlinked SIE. There is no minimum number of models or capabilities." | At least one SIE model doing real work in the demo path, run locally | `config.py` (URL/budget only); `kit/sie.py` (fake-tested) | **Not started** (no SIE inference has ever succeeded here) | 001, 030–035, 041, 044, 073 | live-local smoke JSON + ablation table |
| REQ-02 | "Read what people actually send: At least THREE input formats (e.g. text, voice, photo, PDF, bank or UPI export)…" | text, voice, PDF and ERP CSV (photo optional) | none | Not started | 038, 040, 041, 043, (042) | router + ingest tests; demo shows ≥3 |
| REQ-03 | "…and TWO languages." | English + Hindi (Hinglish Latin and Devanagari) | `kit.india.script_of` | Not started | 019, 020, 039, 071 | per-language eval rows |
| REQ-04 | "Pull out structured records: Typed fields such as amounts, dates, and item codes, not a paragraph of text." | Pydantic models with Decimal money; extraction with verifier | none | Not started | 009–013, 044–046 | extraction F1 with n; verifier test |
| REQ-05 | "Match messy names and references to the right entry in a catalogue, ledger, policy, or customer list…" | SKU, party and scheme matching | `kit.retrieval.HybridIndex` | Not started | 034, 035, 047–049 | top-1 accuracy per language |
| REQ-06 | "…and show how confident it is." | Score + top-2 margin shown in dossier and UI | none | Not started | 035, 047, 067 | confidence on every match |
| REQ-07 | "If it cannot find a match, it says so instead of picking one (abstain)." | Threshold + margin policy → NEEDS_CLARIFICATION + question | none | Not started | 050, 051, 057 | abstain precision/coverage; D3 case |
| REQ-08 | "Make the call using the rules and history that apply to your workflow (e.g. credit, stock, policy terms, past payments)…" | Rules R-101…R-105 over scheme terms + ledger history | none | Not started | 008, 022–027 | worked-example tests; D4 case |
| REQ-09 | "…and explain why." | Templated rationale citing rule, clause and invoice line | none | Not started | 029 | numbers-in-text test |
| REQ-10 | "Reply in the other person's language." | Reply language = detected inbound language | none | Not started | 059 | per-case language test |
| REQ-11 | "Guard model validation: A guard model checks every message before it goes out." | Model + deterministic checks, fail-closed, on 100% of outbound | none | Not started; **blocked by DECISION-02** | 036, 037 | guard test matrix; send path requires verdict |
| REQ-12 | "Human-in-the-loop approval: Anything that commits money waits for a person to approve it." | PENDING_APPROVAL for any non-zero entitlement; human-only APPROVED | `kit.approvals.ApprovalGate`; `human_approval_required` flag | Not started | 012, 028, 063, 068 | state-machine test; D5 case |
| REQ-13 | "Structured output: Produce structured JSON along with the messages it sends." | Schema-validated dossier + outbound payload | none | Not started | 014, 058, 064 | schema drift + validation tests |
| README | "Every project README must begin with these four lines: Workflow… Input… Action… Proof…" | Exactly four labelled lines at the top | none | Not started | 076 | header test |

## Mandatory demonstration requirements

| ID | Official bullet (verbatim) | Planned case (DEMO_CASES_SPEC, DAAVA-007) | Tasks | Status |
|---|---|---|---|---|
| D1 | "Five cases across at least three input formats and two languages." | 5 cases: PDF circular + CSV ledger + WhatsApp text (EN, Hinglish) + voice note (Hindi) | 007, 016–020, 075 | Not started |
| D2 | "One messy reference matched correctly." | Hinglish/voice SKU or retailer alias matched with score | 047, 048, 075 | Not started |
| D3 | "One unclear case where the agent asks instead of guessing." | Ambiguous product mention → question with top-2 options | 050, 057, 075 | Not started |
| D4 | "One case it holds back because of a business rule." | Invoice after scheme expiry (R-101) or duplicate (R-103) | 022, 024, 075 | Not started |
| D5 | "The final output and messages." | Dossier JSON + guarded reply + approval record | 058, 059, 037, 063, 067 | Not started |
| D6 | "State what already exists: Name the closest product anywhere in the world, and what your agent handles that it doesn't." | README section with cited competitor | 077 | Not started |

## Track-level items

| Item (official) | Status | Tasks |
|---|---|---|
| "turns it into a finished transaction, or one that's ready for a person to approve, without anyone retyping anything" | Not started | 056, 058, 063 |
| "Mock APIs and synthetic data are fine" | Policy in place (`apps/daava/data/README.md`) | 016–020 |
| "If you hook it up to something real, that counts in your favour." | Kapso keys exist; live sends deliberately off | 061 (only with explicit user approval) |
| Deadline: "Submission Deadline: December 7, 2026" | 7 days from 2026-12-01 | roadmap |

## Corrections to `docs/REQUIREMENTS_TRACEABILITY.md`

Every "Ready" there should read **Not started** (see banner task DAAVA-006). These target files do not exist:
- `sie_inference/`, `normalizer.py`, `abstention.py`, `engine.py`, `explainer.py`, `responder.py`, `guard.py`

None of its listed tests exist.

---

## Re-scored Status Snapshot (2026-12-01)

Baseline table above preserves the `2026-11-30` (`9d28fb4`) initial audit. Below is the verified status after implementing the end-to-end vertical slice, frontend console, local Whisper/Guard models, blind `holdout-4`, SQLite persistence, async webhook queue, and JSON Schema contracts (`$0`, local SIE on `127.0.0.1:8090`).

| ID | Status (2026-12-01) | Verified Implementation & Evidence |
|---|---|---|
| `REQ-01` | **Done (E)** | 4 active local SIE models in pipeline (`BAAI/bge-m3`, `urchade/gliner_multi_pii-v1`, `openai/whisper-large-v3-turbo`, `fastino/gliguard-LLMGuardrails-300M`) + `Qwen/Qwen3-Reranker-0.6B` benchmarked and retired by decision rule (`RERANKER_DECISION.md`). Proven via `uv run pytest -m live_local -v` (`15 passed`), `sie_smoke_*.json`, `vertical_slice_20261201_131023.json`. |
| `REQ-02` | **Done (E)** | 5 input formats verified: WhatsApp text, voice (`.ogg` via local Whisper + Kapso transcript + `messaging/media.py`), text-layer PDF (`NTL-26-27-1290.pdf`, `SCH-KF-2026-11.pdf`, `POST /circulars/extract`), ERP ledger CSV (`ledger_2026-11.csv` + `ingestion/ledger_csv.py` + `POST /ledger/import` with line-numbered errors), and invoice image OCR (`ingestion/image.py` + `POST /claims/ocr` + `MessageFormat.IMAGE` via local `tesseract-local`). |
| `REQ-03` | **Done (E)** | English, Hinglish (`hi-Latn`), and Hindi Devanagari (`hi-Deva`) verified across `test_message_fixtures.py` (`n=54`), `calibration_dev_20261201_181624.json`, `matching_ablation_holdout4_20261201_182213.json`, and `e2e_eval_test_live_20261202_001850.json`. |
| `REQ-04` | **Done (E)** | Typed Pydantic models with `Decimal` money (`models/money.py`, `scheme.py`, `erp.py`, `claim.py`, `message.py`), page-aware PDF ingestion (`ingestion/pdf.py`), automated scheme-circular extractor & grounded span verifier (`extraction/circular.py`, `extraction/verify.py`, `POST /circulars/extract`), and `EvidenceRef` SHA-256/offset checks (`test_pdf_ingest.py`, `test_extract_circular.py`, `test_extract_verify.py`). |
| `REQ-05` | **Done (E)** | `EntityIndex` + `matcher.py` (`exact`, `BAAI/bge-m3`, size cues) + deterministic `matching/scheme.py` (`resolve_scheme`): blind `holdout-4` (`n=37`) reached `15/20` (`75%` coverage, `0` wrong, `1.0` abstain recall); `en 8/9`, `hi-Latn 3/3`, `hi-Deva 4/8`. |
| `REQ-06` | **Done (E)** | Similarity cosine scores, candidate comparisons, match reasons, and ranks embedded in `ClaimDossier.sku.match` (`backend/engine/pipeline.py`) and rendered in [index.html](../../apps/daava/frontend/src/index.html). |
| `REQ-07` | **Done (E)** | `Outcome.AMBIGUOUS` / `NO_MATCH` routes to `NEEDS_CLARIFICATION` (`ask_product` with 2 pack options) and resumes on follow-up reply (`test_pipeline.py`, `test_pipeline_live.py`, `test_store.py`; `1.0` abstain recall across `dev`, `holdout3`, `holdout4`). |
| `REQ-08` | **Done (E)** | Deterministic Decimal engine (`R-101`..`R-105` in `rules/engine.py`) + ledger netting (`NTL` invoice lines & credit notes) + SQLite persistence (`store/db.py`) blocking post-restart duplicate claims (`test_rules_engine.py`, `test_store.py`). |
| `REQ-09` | **Done (E)** | Deterministic multilingual explanation builder (`engine/explain.py`, EN / `hi-Latn` / `hi-Deva`) citing rules, `fmt_inr` amounts, `EvidenceRef` quotes/page numbers, and invoice lines in `ClaimDossier.explanations`, schema JSON (`schemas/claim_dossier.schema.json`), and console UI (`test_explain.py`). |
| `REQ-10` | **Done (E)** | Replies rendered in detected inbound `Language` (`en`, `hi-Latn`, `hi-Deva` in `messaging/replies.py`). |
| `REQ-11` | **Done (E)** | Two-stage fail-closed guard (`messaging/guard.py`): `fastino/gliguard-LLMGuardrails-300M` (`"safe"` required) + deterministic amount/quantity/promise/PII check (`test_guard.py`, `GUARD_MODEL.md`, `sie_smoke_20261201-130607.json`). |
| `REQ-12` | **Done (E)** | `Claim.transition()` enforces human-only `APPROVED` / `REJECTED` bound to `approval_id` and `dossier_version`; high-value `SENIOR` tier (`>= ₹25,000`); persistent `approvals` and hash-chained `audit` tables (`test_claim_state_machine.py`, `test_console_api.py`, `test_audit_chain.py`). |
| `REQ-13` | **Done (E)** | Canonical Pydantic JSON Schemas committed under `apps/daava/schemas/*.schema.json` (`claim`, `claim_dossier`, `inbound_message`, `outbound_message`), `GET /schemas` endpoint, drift/live validation tests (`test_schemas_in_sync.py`), and dry-run outbox JSON serialization. |
| `README` | **Done (E)** | Root `README.md` and `apps/daava/README.md` open verbatim with `Workflow:`, `Input:`, `Action:`, `Proof:` (`test_readme_header.py`). |
| `D1`–`D5` | **Done (E)** | 5 canonical demo cases across text, voice/transcript, PDF, and ERP CSV run end-to-end locally (`test_pipeline_live.py`, `demo_vertical_slice.py`, console `/demo/replay`). |
| `D6` | **Done (E)** | Closely positioned against **VipraTech Claim Recovery for Distributors** with cited live URLs (`COMPETITOR_STATEMENT.md`, `README.md#what-already-exists`). |
| Agent Tool Loop & Verifiers | **Done (E)** | Typed tools (`backend/agent/tools.py`), `LocalPlanner` (`qwen3.5:2b`) + `ScriptedPlanner` (`backend/agent/planner.py`, `POST /agent/plan`), and 5 deterministic verifiers (`backend/agent/verifiers.py`) wired against live `LedgerView` (`test_agent_tools.py`, `test_planner_scripted.py`, `test_verifiers.py`, `test_agent_live.py`). |
| Submission Readiness (`DAAVA-078`, `DAAVA-080`) | **Done (E)** | Presentation deck and demo video completed by user; `./scripts/check.sh` (`29` + `554` + `0` secret findings), `git archive` clean exclusions, GitHub `secret-scanning` clean (`0` open alerts), and clean-clone check verified on `origin/main`. |
