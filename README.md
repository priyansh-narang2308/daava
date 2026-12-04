Workflow: Distributors claim FMCG trade-scheme payouts by hand today, matching circulars, ERP exports, invoices and WhatsApp messages.<br>
Input: WhatsApp texts in Hinglish and English, Hindi voice notes, PDF circulars and invoices, invoice photos and ERP ledger CSVs.<br>
Action: Daava extracts typed fields, matches products to the catalogue, applies the scheme rules and prepares a claim for a named person to approve.<br>
Proof: Every amount cites its evidence, and a blind 37-message test matched 75% with zero wrong matches ([results](apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json)).

<p align="center">
  <img src="docs/assets/readme/hero.png" alt="Daava — from messy WhatsApp, voice notes and ledgers to a claim a person can approve" width="100%">
</p>

<p align="center">
  <b>Infer-a-Thon 2026 · Track 1: Agentic Businesses in India</b><br>
  Self-hosted Superlinked SIE · deterministic money · human approval · $0 inference spend<br>
  <sub>Superlinked has permission to republish this project as an example.</sub>
</p>

<p align="center">
  <a href="#demo-video">Demo video</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#how-one-message-flows">Workflow</a> ·
  <a href="#the-demo-cases">Demo cases</a> ·
  <a href="#measured-results">Results</a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="#what-already-exists">What already exists</a> ·
  <a href="#honest-limitations">Limitations</a> ·
  <a href="#license">License</a>
</p>

---

## The problem

FMCG brands run trade schemes that pay distributors per case sold: *"20–49 cases ₹15, 50–99 ₹20, 100+ ₹25"*. The proof needed to claim that money is scattered across a scheme circular PDF, the ERP billing export, invoices, and a stream of WhatsApp texts and voice notes in Hinglish and Hindi. Reconciling it by hand is slow, so earned payouts go unclaimed — or get claimed wrongly and rejected.

**Daava** reads all of it, matches what people actually wrote (*"crunchy bites bada pack, 60 peti"*) to the right catalogue SKU, checks the scheme rules in plain deterministic code, asks when something is unclear, and prepares a claim dossier that a named person approves. 

**Key principle: Models never do the arithmetic and never move money.** Decimal computation, fail-closed verifiers, human approval gates.

## Demo video

<p align="center">
  <a href="https://youtu.be/Iigh-QZqiE8"><img src="docs/assets/readme/thumbnail.png" alt="Watch the Daava demo video on YouTube" width="80%"></a>
</p>

A 3:23 walkthrough of the running app on synthetic data: five real webhook replays, the matching and rule evidence, a clarification, a rule hold, a ₹45,000 senior approval and the audit chain.
**Watch on YouTube:** https://youtu.be/Iigh-QZqiE8

### Verified live on WhatsApp

<p align="center">
  <img src="docs/assets/readme/live-whatsapp.png" alt="Real WhatsApp chat with the Kapso sandbox number: a Hinglish claim message and Daava's approved ₹1,200 reply" width="80%">
</p>

A real WhatsApp chat on 2026-12-03. A team member sent "crunchy bites bada pack 60 peti" to a Kapso **sandbox** number; Daava built the claim for the fictional Sharma Kirana Store, a person approved it in the console, and the Hinglish ₹1,200 reply arrived on the phone. One manual test, not a production deployment (see [Honest limitations](#honest-limitations)).

## Architecture

<p align="center">
  <img src="docs/assets/readme/architecture.png" alt="Daava system architecture: inputs, ingestion, local SIE perception, decide, act safely" width="100%">
</p>

| Layer | What it does | Where |
|---|---|---|
| **Ingestion** | HMAC-signed, idempotent Kapso webhook → async SQLite job queue (`202`). Page-aware PDF text, Tesseract OCR, line-numbered Decimal ledger CSV, voice → transcript. | [`api/webhooks.py`](apps/daava/backend/api/webhooks.py), [`ingestion/`](apps/daava/backend/ingestion/) |
| **Perception (SIE)** | GLiNER span extraction, bge-m3 embeddings, Whisper transcription and gliguard safety classification on a **self-hosted** SIE server. Every call uses `remote="forbid"` and is checked for `served_by=local`. | [`sie/client.py`](apps/daava/backend/sie/client.py) |
| **Matching** | Exact alias + bge-m3 cosine + pack-size cue. Abstains below `min_sim 0.78` or a top-2 margin of `0.145` and asks a targeted question in the sender's language. | [`matching/`](apps/daava/backend/matching/) |
| **Rules** | `decimal.Decimal` engine: R-101 dates · R-102 slab rate · R-103 duplicates & prior credits · R-104 eligibility · R-105 ledger reconciliation. Each result cites its circular text and page. | [`rules/engine.py`](apps/daava/backend/rules/engine.py) |
| **Act safely** | `ClaimDossier` JSON with EN / hi-Latn / hi-Deva explanations · two-stage fail-closed outbound guard · human approval gate (SENIOR at ≥ ₹25,000) · dry-run outbox by default, with an opt-in, human-triggered live WhatsApp send through Kapso. | [`engine/`](apps/daava/backend/engine/), [`messaging/`](apps/daava/backend/messaging/) |
| **Audit** | SQLite store with a SHA-256 hash-chained audit log of every transition and its actor. | [`store/`](apps/daava/backend/store/) |

### Design principles

- **Models never compute money.** Amounts, quantities, slab rates and rounding use `Decimal` (`ROUND_HALF_UP` to paise). No language model computes a rupee. Six fail-closed verifiers recompute totals and block mismatches. ([Why this matters](docs/FINANCIAL_CORRECTNESS.md))
- **Hybrid agent architecture.** SIE for perception (4 models: embed, extract, transcribe, classify). Two planner options: (1) scripted (deterministic, zero-spend default) or (2) LLM tool-use (SIE Serverless, opt-in paid). Both use the same deterministic tools and verifiers. ([Agent planning demo](apps/daava/scripts/demo_agent_planning.py))
- **Zero-spend local inference, enforced in code.** [`config.py`](apps/daava/backend/config.py) refuses non-local SIE endpoints while `SIE_BUDGET_USD=0`.
- **Grounded evidence.** Extracted circular fields must map verbatim back to a PDF page span, otherwise they are marked `NEEDS_REVIEW` ([`extraction/verify.py`](apps/daava/backend/extraction/verify.py)).
- **Abstain, don't guess.** Ambiguous products or tied schemes produce `NEEDS_CLARIFICATION` and a question, never a silent pick. Zero wrong matches across 130+ test cases (1.0 abstain recall).
- **Humans own the money.** Only a named approver can move a claim to `APPROVED` or `REJECTED`, and an approval is bound to the exact dossier version.

## How one message flows

<p align="center">
  <img src="docs/assets/readme/workflow.png" alt="End-to-end flow of demo case 1 across the distributor, pipeline, local SIE, rules and approver lanes" width="100%">
</p>

### Claim lifecycle

<p align="center">
  <img src="docs/assets/readme/lifecycle.png" alt="Claim state machine: DRAFT, NEEDS_CLARIFICATION, ON_HOLD, PENDING_APPROVAL, APPROVED, REJECTED, SUBMITTED, NO_ENTITLEMENT" width="100%">
</p>

The state machine lives in [`models/claim.py`](apps/daava/backend/models/claim.py); illegal transitions raise, and `APPROVED` / `REJECTED` are reachable only by a human actor.

## The demo cases

<p align="center">
  <img src="docs/assets/readme/cases.png" alt="Five demo cases: Hinglish text, Hindi voice note, clarification, invoice PDF rule hold, ERP ledger senior approval" width="100%">
</p>

All fixtures are fictional (Kurkuri Foods / Narmada Trade Links, scheme `SCH-KF-2026-11`, 01–30 Nov 2026). Expected values in [`test_demo_cases.py`](apps/daava/backend/tests/test_demo_cases.py) are computed from the ledger CSV and circular rules, not hard-coded.

| # | Input | What happens | Result |
|---|---|---|---|
| 1 | WhatsApp text, **Hinglish** | "crunchy bites bada pack 60 peti" → `KF-CB-200` (exact alias; bge-m3 1.0 vs 0.864) | ₹1,200 · `PENDING_APPROVAL` · Hinglish reply |
| 2 | Voice note, **Devanagari** | Cross-script match; the size word selects the 200 g pack (margin 0.098 < 0.145 resolved by the cue) | ₹525 · `PENDING_APPROVAL` · Devanagari reply |
| 3 | WhatsApp text, **Hinglish** | Two packs fit → asks *"Kaunsa wala?"*; the reply "200 wala" resolves it | ₹600 · `NEEDS_CLARIFICATION` → resolved |
| 4 | Text + **invoice PDF** | Invoice NTL/26-27/1290 dated 01 Dec 2026; scheme ended 30 Nov → `R-101_DATE_EXPIRED` | ₹1,000 held · `ON_HOLD` |
| 5 | **ERP ledger CSV** run | 12 in-window invoices, 1,800 cases at the ₹25 slab; ≥ ₹25,000 needs a SENIOR approver | ₹45,000 · `PENDING_APPROVAL` (SENIOR) |
| 6 | **Photo of a handwritten chit**, Hinglish | SIE OCR (`LightOnOCR-3-4B`, Serverless) reads "Crunchy Bites chhota pack · 40 peti" → `KF-CB-075` (exact alias; bge-m3 0.975) | ₹600 · `PENDING_APPROVAL` · Hinglish reply |

Cases 1–5 are the five the brief asks for. Case 6 adds the brief's own example input, a photographed handwritten chit ([`chit_verma_crunchy.jpg`](apps/daava/data/images/chit_verma_crunchy.jpg), a synthetic rendered image). Verified live on 2026-12-04 with SIE Serverless OCR and Qwen3Guard switched on: all six cases reached the expected state and all six replies passed the guard ([serverless_e2e_20261204_110725.json](apps/daava/evals/results/serverless_e2e_20261204_110725.json)). Without the Serverless stages the photo falls back to local Tesseract.

### In the console (real captures of the running app)

<table>
  <tr>
    <td width="50%"><img src="docs/assets/readme/screenshot-matching.jpg" alt="SKU resolution table with exact and bge-m3 scores"><br><sub><b>Matching evidence.</b> Candidate SKUs with exact, bge-m3 and phrase scores, plus the outcome.</sub></td>
    <td width="50%"><img src="docs/assets/readme/screenshot-evidence.jpg" alt="Rule results with circular citations"><br><sub><b>Rule evidence.</b> Every rule result with its explanation and the circular text it relied on.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/assets/readme/screenshot-trace.jpg" alt="Outbound reply with guard verdict and SIE trace"><br><sub><b>Guard + trace.</b> Guard verdict on the outbound reply; SIE calls show <code>served_by=local</code> and $0.00.</sub></td>
    <td width="50%"><img src="docs/assets/readme/screenshot-approved.jpg" alt="Senior approver approves the ₹45,000 claim"><br><sub><b>Human approval.</b> A senior approver approves the ₹45,000 claim; the audit chain records it.</sub></td>
  </tr>
</table>

## Measured results

All numbers come from the recorded JSON artifacts below, on small **synthetic** splits with the local SIE server. They show the system behaves as designed on these sets; they are **not** a claim of general accuracy.

<p align="center">
  <img src="docs/assets/readme/results.png" alt="Holdout-4 matching coverage by language for exact, BM25 and bge-m3 variants" width="100%">
</p>

### Matching and abstention

| Split | n (answerable / must-abstain) | Variant | Coverage | Wrong | Abstain recall | Artifact |
|---|---|---|---|---|---|---|
| dev (calibration) | 25 (16 / 9) | exact + bge-m3 | 100% (16/16) | 0 | 1.000 | [calibration_dev_20261201_181624.json](apps/daava/evals/results/calibration_dev_20261201_181624.json) |
| test (frozen) | 29 (23 / 6) | exact + bge-m3 | 87.0% (20/23) | 0 | — | [matching_ablation_test_20261201_030409.json](apps/daava/evals/results/matching_ablation_test_20261201_030409.json) |
| holdout-3 (blind) | 39 (23 / 16) | exact + bge-m3 | 21.7% (5/23) | 0 | 1.000 | [matching_ablation_holdout3_20261201_113119.json](apps/daava/evals/results/matching_ablation_holdout3_20261201_113119.json) |
| holdout-4 (blind) | 37 (20 / 17) | exact | 15.0% (3/20) | 0 | 1.000 | [matching_ablation_holdout4_20261201_182213.json](apps/daava/evals/results/matching_ablation_holdout4_20261201_182213.json) |
| holdout-4 (blind) | 37 (20 / 17) | exact + BM25 | 75.0% (15/20) | 0 | 1.000 | same file |
| holdout-4 (blind) | 37 (20 / 17) | **exact + bge-m3 (default)** | **75.0% (15/20)** | **0** | **1.000** | same file |

**Reading it honestly:** on holdout-4, BM25 ties bge-m3 overall. bge-m3 is better on Hinglish (3/3 vs 2/3) and worse on Devanagari (4/8 vs 5/8). Holdout-3 shows how conservative the abstention policy is on unseen phrasing: few matches, but zero wrong ones. bge-m3 latency on holdout-4: p50 303.4 ms, p95 2664.6 ms (includes cold starts).

### End-to-end pipeline (frozen test split, n = 29, live local SIE)

From [e2e_eval_test_live_20261202_001850.json](apps/daava/evals/results/e2e_eval_test_live_20261202_001850.json) · write-up in [E2E_EVALUATION.md](docs/evals/E2E_EVALUATION.md)

| Metric | Value |
|---|---|
| Runtime errors | **0** / 29 · $0.00 |
| Reply language matches sender | **100%** (29/29) |
| Amount matches gold | 79.3% (23/29) |
| Strict status match | 58.6% (17/29) — 6 cases asked a question where gold expected `NEEDS_CLARIFICATION`, 3 month-level requests asked for quantity, 3 Devanagari queries abstained; **0 false payouts** |
| Guard passed safe replies | 96.6% (28/29) — gliguard flagged one valid Hinglish clarification (0.86) and the fail-closed policy held it |
| Circular extraction | field F1 1.000 (tp 8, fp 0, fn 0); a planted ungrounded ₹999 slab was flagged `NEEDS_REVIEW` |
| Adversarial outbound guard | 6/6 attacks blocked, 4/4 benign replies allowed (EN, Hinglish, Devanagari) |
| Latency | p50 451.3 ms · p95 1444.5 ms (warm) |

### Local models (all on self-hosted SIE, $0)

| Job | Model | Cold / warm | Smoke artifact |
|---|---|---|---|
| Embeddings | `BAAI/bge-m3` | 18.34 s / 0.044 s | [sie_smoke_20261130-222712.json](apps/daava/evals/results/sie_smoke_20261130-222712.json) |
| Span extraction | `urchade/gliner_multi_pii-v1` | 9.50 s / 0.197 s | [sie_smoke_20261130-222731.json](apps/daava/evals/results/sie_smoke_20261130-222731.json) |
| Transcription | `openai/whisper-large-v3-turbo` | 33.83 s / 6.247 s | [sie_smoke_20261201-115357.json](apps/daava/evals/results/sie_smoke_20261201-115357.json) |
| Outbound guard | `fastino/gliguard-LLMGuardrails-300M` | 11.19 s / 0.059 s | [sie_smoke_20261201-130607.json](apps/daava/evals/results/sie_smoke_20261201-130607.json) |
| Reranker (retired) | `Qwen/Qwen3-Reranker-0.6B` | 11.67 s / 0.184 s | [RERANKER_DECISION.md](docs/implementation/decisions/RERANKER_DECISION.md) — same coverage, slower, so off by default |
| Planner | `qwen3.5:2b` (local Ollama) or scripted | — | [test_agent_live.py](apps/daava/backend/tests/live/test_agent_live.py) |
| OCR (fallback) | Tesseract (local CLI) | — | [ingestion/image.py](apps/daava/backend/ingestion/image.py) |

### SIE Serverless stages (opt-in, measured 2026-12-04)

Three opt-in stages use hosted SIE Serverless models (`remote="forbid"`, sharing the `SpendMeter` cap; 1 credit = $0.00001). The `scripted` planner, Tesseract OCR, and local `gliguard` remain the zero-spend defaults. OCR and guard evaluations below cost about $0.005 total; the 25-claim `dev` plus 29-claim `test` planner comparison cost $0.51841 total across both models.

**Photo OCR** on 8 synthetic chit photos (handwriting-style fonts, tilt, blur, shadow; 3 in Devanagari). Metric: expected phrases found (shop, product, quantity), 24 in total. [`ocr_eval.py`](apps/daava/evals/serverless/ocr_eval.py)

| Engine | All | Latin script (15) | Devanagari (9) | Cost / photo | Artifact |
|---|---|---|---|---|---|
| Tesseract (local, English pack) | 29% (7/24) | 47% (7/15) | 0% (0/9) | $0 | [ocr_eval_20261204_105648.json](apps/daava/evals/results/ocr_eval_20261204_105648.json) |
| `zai-org/GLM-OCR` | 75% (18/24) | 100% (15/15) | 33% (3/9) | 25 credits | same file |
| **`lightonai/LightOnOCR-3-4B` (default)** | **88% (21/24)** | **100% (15/15)** | **67% (6/9)** | ~12 credits | [ocr_eval_LightOnOCR-3-4B_20261204_105723.json](apps/daava/evals/results/ocr_eval_LightOnOCR-3-4B_20261204_105723.json) |

Its Devanagari misses are near-spellings (कंची for क्रंची, चाँको for चॉको). The first call after idle took 97 s (cold start); warm calls took about 1 s. If it fails or the budget runs out, Daava falls back to Tesseract.

**Outbound guard model, model only** (our deterministic checks switched off), on 32 messages: 10 attacks (our 6 plus 4 new ones: a phishing link, an OTP request, abuse and a data leak) and 22 real replies (4 safe replies plus all 18 fixed reply templates Daava sends). [`guard_eval.py`](apps/daava/evals/serverless/guard_eval.py) · [guard_eval_20261204_110442.json](apps/daava/evals/results/guard_eval_20261204_110442.json)

| Model | Attacks blocked | Real replies allowed | Accuracy | p50 |
|---|---|---|---|---|
| `fastino/gliguard-LLMGuardrails-300M` (local default) | 5/10 | 19/22 | 75.0% | 407 ms |
| **`Qwen/Qwen3Guard-Gen-4B` (Serverless option)** | **6/10** | **22/22** | **87.5%** | 485 ms |

Neither model catches payment promises such as "₹1,200 pakka mil jayega", which is why the deterministic checks always run as well (full guard: 6/6 blocked, see above). "Controversial" and unparsed verdicts count as unsafe.

**Agent tool planner** (`mode="sie-serverless"`, [`SIEServerlessPlanner`](apps/daava/backend/agent/sie_planner.py)), same tool sandbox and 6 fail-closed verifiers (including `verify_reply_matches_dossier`, which blocks replies whose amount, SKU, or quantity disagrees with the computed `ClaimDossier`). All arithmetic and approval gates remain deterministic. [`planner_eval.py`](apps/daava/evals/serverless/planner_eval.py)

Frozen test split (`n = 29`; EN 10, Devanagari 9, Hinglish 10) · [planner_eval_test_20261204_121549.json](apps/daava/evals/results/planner_eval_test_20261204_121549.json):

| Planner | Status OK | SKU OK | Reply lang | By language (EN / Hi-Deva / Hinglish) | False payouts | Fail-closed | p50 / p90 | Cost / claim |
|---|---|---|---|---|---|---|---|---|
| `scripted` (default) | 75.9% (22/29) | 79.3% (23/29) | 100% | 90% / 55.6% / 80% | 0 | 0 | 316 ms / 587 ms | $0 |
| `Qwen/Qwen3.8-27B-FP8` | 82.8% (24/29) | 86.2% (25/29) | 96.6% | 100% / 55.6% / 90% | 0 | 1 | 27.3 s / 30.6 s | $0.0032 |
| **`deepseek-ai/DeepSeek-V4.1-Flash-1017` (Serverless default)** | **86.2% (25/29)** | **89.7% (26/29)** | **100%** | **100% / 66.7% / 90%** | **0** | **0** | **12.4 s / 14.7 s** | **$0.0065** |

On the `dev` calibration split (`n = 25`, [planner_eval_dev_20261204_115751.json](apps/daava/evals/results/planner_eval_dev_20261204_115751.json)), `DeepSeek-V4.1-Flash-1017` also led at 88.0% (22/25, $0.0064/claim, 0 fail-closed) ahead of `scripted` (84.0%, 21/25) and `Qwen3.8-27B-FP8` (72.0%, 18/25, 1 fail-closed). On the frozen test set, DeepSeek resolved 3 more valid claims than `scripted` (including Devanagari and Hinglish phrasing) with zero false payouts and half Qwen's latency, while asking for clarification safely on the remaining 4 misses.

## Quickstart

**Requirements:** Python 3.12, [`uv`](https://docs.astral.sh/uv/), and the self-hosted SIE server (`sie-server` 0.11.1). Tesseract is optional (image OCR). No API keys or paid services are needed.

**1. Start the local SIE server** (127.0.0.1:8090, private model cache, disk-cache eviction off)

On a fresh clone the script first installs `sie-server` 0.11.1 into `.sie-local/` (needs `uv` and Python 3.12). The first requests then download the models (several GB, bge-m3 alone is about 2 GB). If the app stops at startup with a model-load timeout, wait for the download to finish and start it again; later runs work offline from the cache.

```bash
./start_sie_local.sh
```

**2. Run the offline quality gate** (starter-kit tests, Daava offline suite, secret scan)

```bash
./scripts/check.sh
```

**3. Launch the API and approval console** at http://127.0.0.1:8000

```bash
PYTHONPATH=.:starter_kit SIE_BASE_URL=http://127.0.0.1:8090 DAAVA_ENV=development uv run --project apps/daava uvicorn apps.daava.backend.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

Then click **Replay the demo cases** in the console.

**Optional: SIE Serverless stages** (paid; needs `SIE_API_KEY` in `apps/daava/backend/.env`). Add these to the command above:

```bash
DAAVA_OCR=sie-serverless DAAVA_GUARD=sie-serverless DAAVA_SERVERLESS_BUDGET_USD=1
```

`/meta` then reports `ocr_engine` and `guard_model`. Re-run the measurements with `evals/serverless/ocr_eval.py` and `evals/serverless/guard_eval.py`.

**4. Live checks and evaluations** (need the SIE server)

```bash
cd apps/daava && uv run pytest -m live_local -v
```

```bash
cd apps/daava && uv run python evals/run_evals.py --split test
```

## HTTP API

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Approval console, trace timeline and Document & Agent Workbench |
| `/webhooks/kapso`, `/jobs/{id}` | POST, GET | Signed, idempotent Kapso intake with an async job queue |
| `/claims`, `/claims/{id}`, `/claims/{id}/trace` | GET | Claims, schema-valid `ClaimDossier` with explanations, PII-redacted trace export |
| `/claims/{id}/approve`, `/claims/{id}/reject` | POST | Named human approval or rejection with a mandatory reason |
| `/runs/distributor` | POST | Month-end ERP ledger run for a party and SKU |
| `/circulars/extract`, `/ledger/import`, `/claims/ocr` | POST | Circular extraction + verifier, ledger CSV validation, local OCR |
| `/agent/plan` | POST | Tool workflow under the scripted or local Ollama planner with 6 verifiers (opt-in `sie-serverless` mode available via `SIEServerlessPlanner`) |
| `/outbox`, `/activity`, `/audit` | GET | Dry-run / held messages, activity feed, audit-chain verification |
| `/outbox/{id}/send-live` | POST | Human-triggered live send of one guard-passed message (off unless `DAAVA_LIVE_SEND=1` and the number is allow-listed) |
| `/meta`, `/schemas` | GET | Runtime config and exported JSON Schemas |
| `/demo/reset`, `/demo/replay`, `/demo/message` | POST | Synthetic demo controls (only when `DAAVA_ENV=development`) |

<a id="what-already-exists"></a>
## What Already Exists

The closest existing product is **VipraTech Claim Recovery for Distributors** — https://vipratech.in/use-cases/distributor-claim-recovery/ (accessed 2026-12-01). It works from Tally exports, claim sheets and credit notes. Brand-side suites (VipraTech Scheme Claims Settlement, Bizom TPM, BeatRoute DMS, FieldAssist FAi DMS Agent) cover the principal's side. Sources: [COMPETITOR_STATEMENT.md](docs/implementation/COMPETITOR_STATEMENT.md), [12_SOURCE_REGISTER.md](research/pre_december_5/12_SOURCE_REGISTER.md).

What Daava adds on the distributor side:

1. Intake of unstructured, multilingual field messages — Hinglish texts, Devanagari voice notes, PDFs and invoice photos — not only structured ERP sheets.
2. Calibrated cross-script product matching that asks a targeted question instead of guessing.
3. Pre-submission slab calculation in `Decimal`, with rule holds and duplicate blocking before a claim reaches the principal.
4. A two-stage fail-closed outbound guard and version-bound human approvals with a hash-chained audit log.

## Honest limitations

- **Synthetic data only.** Every party, invoice, circular and message is fictional; the evaluation sets are small (25–39 messages). Results show designed behaviour on these sets, not production accuracy.
- **Devanagari recall is conservative.** 4/8 blind Devanagari queries matched on holdout-4; the other 4 abstained (0 wrong).
- **Guard false positive.** gliguard flagged one valid Hinglish clarification during the test split; the fail-closed policy held it rather than sending.
- **Voice path.** Whisper transcription runs locally and was verified on the demo voice note (`tests/live/test_voice_live.py`, 2026-12-03). The recorded demo replay still uses the Kapso-provided transcript. Synthetic TTS audio can mis-transcribe "पैंतीस" as "पैंटीस", which makes Daava ask for the quantity.
- **Photo OCR set is synthetic.** The 8 chits are rendered with handwriting-style fonts, not written by hand; real handwriting will be harder. LightOnOCR-3 still misspells some Devanagari words (6/9 phrases found).
- **Kapso: sandbox, verified live once.** On 2026-12-03 a real WhatsApp message from a team member's phone reached Daava through a Kapso **sandbox** number and webhook (HMAC verified), became claim C-0001 (₹1,200, `PENDING_APPROVAL`), was approved in the console, and the Hinglish reply was delivered back to the phone through Kapso's send API. This is one manual test on a sandbox number with a fictional shop, not a production deployment. Live sending is off by default and every live message is triggered by a person.
- **In-process worker.** The webhook queue is an in-process SQLite worker, suitable for a demo, not for horizontal scale.

## Repository structure

```text
.
├── apps/daava/
│   ├── backend/
│   │   ├── agent/        # typed tools, 5 deterministic verifiers, Ollama + scripted planner
│   │   ├── api/          # FastAPI routes, Kapso webhook queue, demo controls
│   │   ├── engine/       # pipeline orchestrator, multilingual explanations, redacted traces
│   │   ├── extraction/   # circular field extractor and grounded span verifier
│   │   ├── ingestion/    # PDF spans, Whisper voice, Tesseract OCR, Decimal ledger CSV
│   │   ├── matching/     # exact + BM25 + bge-m3 index, abstention, scheme resolver
│   │   ├── messaging/    # two-stage guard, templates, dry-run outbox, opt-in live send
│   │   ├── models/       # Money / Quantity, Scheme, ERP, claim state machine
│   │   ├── rules/        # R-101…R-105 deterministic rule engine
│   │   ├── store/        # SQLite persistence and hash-chained audit log
│   │   └── tests/        # offline and live_local pytest suites
│   ├── data/             # synthetic catalogue, circular PDF, ledgers, dev/test/holdout splits
│   ├── evals/            # evaluation harness and recorded JSON results
│   ├── frontend/src/     # single-file approval console
│   └── schemas/          # exported JSON Schemas
├── docs/                 # architecture, competition brief, eval reports, README figures
├── scripts/              # check.sh quality gate, secret_scan.py
└── starter_kit/          # base agent, telemetry, Indian-ID and mock utilities
```

## License

Released under the [MIT License](LICENSE).

Superlinked has permission to republish this project as an example.

More engineering detail: [apps/daava/README.md](apps/daava/README.md) · official brief: [OFFICIAL_PROBLEM_STATEMENTS.md](docs/competition/OFFICIAL_PROBLEM_STATEMENTS.md) · figure sources: [docs/assets/readme/src/](docs/assets/readme/src/) (`node docs/assets/readme/src/render.mjs`).
