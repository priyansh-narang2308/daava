"""Generates TASK_BACKLOG.md and TASK_DEPENDENCIES.md from one task table.

Single source of truth so the backlog, matrix, Mermaid graph, critical path
and MoSCoW lists can never disagree. Validates: unique ids, deps exist,
deps scheduled on the same or an earlier day, no cycles.
"""
import sys, pathlib, collections

OUT = pathlib.Path(sys.argv[1])
B = "apps/daava/backend"
T = []

def t(id, title, prio, ws, mos, day, hrs, deps, req, demo, files, current, objective, change, instr, accept, tests, risk):
    T.append(dict(id=f"DAAVA-{id:03d}", n=id, title=title, prio=prio, ws=ws, mos=mos, day=day, hrs=hrs,
                  deps=[f"DAAVA-{d:03d}" for d in deps], req=req, demo=demo, files=files, current=current,
                  objective=objective, change=change, instr=instr, accept=accept, tests=tests, risk=risk))

# ---------------------------------------------------------------- Day 1: foundation + vertical slice
t(1, "Make config zero-spend and local by default", "P0", "Security/Config", "Must", 1, 1.5, [], "REQ-01", "All",
  f"{B}/config.py, {B}/tests/test_config.py",
  "Default `SIE_BASE_URL` is the paid Serverless endpoint; `host` defaults to 0.0.0.0; `_load_superlinked_fallback()` reads an API key from a plaintext `superlinked.txt` at repo root.",
  "Defaults that cannot spend money or expose the server.",
  "Default SIE URL -> `http://127.0.0.1:8090`; default host -> `127.0.0.1`; delete the `superlinked.txt` fallback; refuse a non-local SIE URL while `SIE_BUDGET_USD == 0`.",
  "Change the defaults in `Settings`. Remove `_load_superlinked_fallback` and its call. Add a `validate()` that raises `ConfigError` when `not is_sie_local and sie_budget_usd == 0`. Keep `repr=False` on secrets.",
  "Fresh env with no variables -> local URL, 127.0.0.1, `is_zero_spend` True. Serverless URL + budget 0 -> `ConfigError`. No code path reads `superlinked.txt`.",
  "Update `test_config_defaults`; add `test_serverless_refused_at_zero_budget`, `test_no_plaintext_key_fallback` (grep the module source).",
  "Low. Existing `.env` sets the Serverless URL, so the app will refuse to start until the user edits `.env` (intended).")
t(2, "Track a safe `.env.example`", "P0", "Security/Config", "Must", 1, 0.5, [1], "—", "—",
  ".gitignore, apps/daava/backend/.env.example",
  "`.env.*` in `.gitignore` also ignores `.env.example`; the file exists only locally and is untracked.",
  "Contributors can see every setting without seeing any secret.",
  "Add `!.env.example` / `!**/.env.example` negation; create the example with every key and empty secret values.",
  "Edit `.gitignore`; write the example from `Settings` fields; run `git check-ignore -v` to confirm it is no longer ignored and `.env` still is.",
  "`git check-ignore apps/daava/backend/.env` exits 0; `git check-ignore apps/daava/backend/.env.example` exits 1; example contains no value longer than a placeholder.",
  "`scripts/secret_scan.py` (DAAVA-005) passes on the example.",
  "Low.")
t(3, "Create the Daava Python project", "P0", "Infrastructure", "Must", 1, 1.5, [1], "REQ-01", "All",
  "apps/daava/pyproject.toml, apps/daava/uv.lock",
  "No `pyproject.toml` for Daava; tests only run via ad-hoc `uv run --with pytest`. Old plan (Task 4) adds an OpenAI SDK and SQLAlchemy, which nothing needs.",
  "One reproducible environment for backend, tests and scripts.",
  "uv project, Python 3.12: `fastapi`, `uvicorn`, `pydantic>=2`, `sie-sdk==0.11.1`, `pypdf`, `httpx`; dev: `pytest`. Depend on `starter_kit` as a local path package for `kit.*`. No OpenAI, Anthropic or ORM dependency.",
  "`uv init --package` in `apps/daava`; add deps; add `[tool.pytest.ini_options]` with `testpaths` and a `live_local` marker skipped by default.",
  "`cd apps/daava && uv run pytest -q` passes the 5 existing tests; `import kit.india` works inside the project.",
  "Existing 5 config tests; new `test_kit_importable`.",
  "Medium: `starter_kit` path-dependency packaging. Fallback: add `starter_kit` to `PYTHONPATH` in pytest config.")
t(4, "One-command check script", "P0", "Infrastructure", "Must", 1, 0.5, [3], "—", "—",
  "scripts/check.sh",
  "Two test suites, run differently, no single entry point.",
  "A single gate every task must pass before it is marked done.",
  "Script runs starter_kit tests, Daava tests and the secret scan; exits non-zero on any failure.",
  "Bash with `set -euo pipefail`; no network; print a one-line summary per suite.",
  "`./scripts/check.sh` exits 0 on a clean tree and non-zero when a test is broken on purpose.",
  "Manual negative check recorded in IMPLEMENTATION_PROGRESS.md.",
  "Low.")
t(5, "Secret scanner for the working tree", "P0", "Security/Config", "Must", 1, 1, [4], "—", "—",
  "scripts/secret_scan.py",
  "Audit scan (2026-11-30) found no live secret in tracked files or history; nothing prevents a future commit of one.",
  "Catch keys before they are committed, without printing them.",
  "Pattern scan (sk-*, long base64/hex near KEY/TOKEN/SECRET, `API=`) over tracked + staged files; allow-list fixture paths; output path:line and type only, never the value.",
  "Python stdlib; allow-list `research/_sources/**` vendor examples and fictional PII fixtures explicitly; wire into `check.sh`.",
  "A planted fake key in a temp file is reported with path and type and no value; the current tree passes.",
  "`test_secret_scan_masks_value`, `test_secret_scan_allowlist`.",
  "Low. False positives in vendor docs are handled by allow-list.")
t(6, "Mark overclaims and fabricated numbers in existing docs", "P0", "Documentation", "Must", 1, 1.5, [], "All", "All",
  "docs/REQUIREMENTS_TRACEABILITY.md, docs/EVALUATION_PLAN.md, docs/DEMO_SCRIPT.md, docs/RISK_REGISTER.md, docs/ARCHITECTURE.md, docs/PROJECT_DECISION.md",
  "Traceability marks all 13 requirements \"Ready\" against files that do not exist; EVALUATION_PLAN lists baseline numbers with no script; DEMO_SCRIPT claims $0.03/claim unmeasured; RISK_REGISTER cites a wrong path/default; PROJECT_DECISION quotes an organizer sentence absent from the official file.",
  "No document claims more than the code proves.",
  "Add a dated status banner at the top of each file pointing to `docs/implementation/`. Do not delete or rewrite the original text (preserve-originals rule).",
  "Banner: \"Audit 2026-11-30: statuses/numbers below are planning targets, not results. See docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md.\" Strike nothing; annotate each unsupported number inline with `[unmeasured]`.",
  "Every listed file starts with the banner; `grep -n \"Ready\" REQUIREMENTS_TRACEABILITY.md` lines are covered by the banner; no original sentence removed (`git diff --stat` shows only additions).",
  "Review only (docs).",
  "Low.")
t(7, "Freeze one canonical set of five demo cases", "P0", "Demo", "Must", 1, 1.5, [6], "D1–D5", "All",
  "docs/implementation/DEMO_CASES_SPEC.md",
  "PROJECT_DECISION and the research dossier disagree (₹1,200 vs ₹1,040; \"biscuit\" vs \"Maggi\"; Nov 18 vs Nov 25/28 dates; abstention margin 0.10 vs 0.15).",
  "One spec that fixtures, tests, UI and README all follow.",
  "Write the 5 cases: input format, language, expected status, reason codes, expected entitlement (as a formula over fixture data, not a hard-coded result).",
  "Use fictional brands and parties. Cover >=3 formats (text, voice, PDF + CSV) and >=2 languages (English, Hinglish/Hindi). Record each disagreement and which value was chosen. **Needs team sign-off** (DECISION-03).",
  "Spec maps each official demo bullet to a case; every expected amount is derivable from fixture rows by hand.",
  "Becomes the source for `tests/e2e/test_demo_cases.py` (DAAVA-075).",
  "Medium: team may prefer the original numbers; cheap to change before fixtures exist.")
t(8, "Write the scheme rules specification", "P0", "Financial Engine", "Must", 1, 2, [7], "REQ-08, REQ-09", "D3",
  "docs/implementation/RULES_SPEC.md",
  "ARCHITECTURE R-104 adds \"applicable GST\" generically, contradicting the brief; no precise rule semantics exist.",
  "Unambiguous, testable rule definitions before code.",
  "Define R-101 validity window, R-102 slab, R-103 duplicate, R-104 eligibility, R-105 ledger reconciliation, R-106 approval threshold: inputs, Decimal rounding (ROUND_HALF_UP to paise), timezone (IST), boundary behaviour, reason codes.",
  "Decide GST explicitly: entitlement computed on the scheme's stated base; GST treatment is out of scope unless the circular states it [ours].",
  "Each rule has: formula, inclusive/exclusive boundaries, 2+ worked examples, reason code string.",
  "Worked examples become parametrised tests in DAAVA-022…027.",
  "Low.")
t(9, "Money and quantity value types", "P0", "Domain Model", "Must", 1, 1, [3], "REQ-04", "All",
  f"{B}/models/money.py",
  "`models/` holds only a docstring.",
  "No float ever touches money.",
  "`Money` (Decimal paise-exact, INR), `Quantity` (Decimal + unit: case/piece), parsing from strings via `kit.india.parse_amount`, formatting via `kit.india.fmt_inr`.",
  "Pydantic v2 types; reject floats at construction; arithmetic returns `Money`; rounding only via one helper.",
  "`Money(\"12 hazaar\") == Money(\"12000\")`; float input raises; `fmt_inr` gives `₹12,000.00`.",
  "`test_money.py`: parsing, rounding, float rejection, Devanagari digits.",
  "Low.")
t(10, "Scheme model", "P0", "Domain Model", "Must", 1, 1, [9], "REQ-04", "D1, D3",
  f"{B}/models/scheme.py",
  "Missing.",
  "Typed representation of a trade-scheme circular.",
  "`Scheme` (id, brand, valid_from, valid_to, region, eligible SKUs, slabs, payout basis), `Slab` (min_qty, max_qty, payout_per_unit), each field carrying an `EvidenceRef`.",
  "Validators: valid_from <= valid_to, slabs non-overlapping and sorted.",
  "Invalid circulars (overlapping slabs, reversed dates) raise validation errors.",
  "`test_scheme_model.py`.",
  "Low.")
t(11, "ERP master and ledger models", "P0", "Domain Model", "Must", 1, 1, [9], "REQ-04", "D1, D2",
  f"{B}/models/erp.py",
  "Missing.",
  "Typed catalogue, parties, invoices and ledger history.",
  "`Sku` (code, name, aliases, pack size), `Party` (id, name, aliases, fictional GSTIN), `InvoiceLine`, `LedgerEntry` (incl. past credit notes).",
  "GSTIN validated with `kit.india` checksum; aliases normalised lower-case NFC.",
  "Bad GSTIN checksum rejected; aliases deduplicated.",
  "`test_erp_model.py`.",
  "Low.")
t(12, "Claim, evidence and status state machine", "P0", "Domain Model", "Must", 1, 1.5, [10, 11], "REQ-04, REQ-12, REQ-13", "All",
  f"{B}/models/claim.py",
  "Missing.",
  "A claim that always knows its evidence and its legal next states.",
  "`EvidenceRef` (doc id, sha256, page, char span, quote), `ClaimLine`, `Claim`, `ClaimStatus` {DRAFT, NEEDS_CLARIFICATION, ON_HOLD, PENDING_APPROVAL, APPROVED, REJECTED, SUBMITTED} with an explicit transition table.",
  "Transitions only via `claim.transition(to, actor, reason)`; illegal transition raises; APPROVED requires a human actor.",
  "DRAFT->APPROVED directly raises; every ClaimLine has >=1 EvidenceRef.",
  "`test_claim_state_machine.py` (full transition table).",
  "Low.")
t(13, "Inbound and outbound message models", "P0", "Domain Model", "Must", 2, 1, [9], "REQ-02, REQ-06, REQ-07", "All",
  f"{B}/models/message.py",
  "Missing.",
  "One shape for everything that comes in or goes out.",
  "`InboundMessage` (channel, format, detected language/script, raw ref, sender), `OutboundMessage` (language, text, structured payload, guard verdict, approval id).",
  "Enums for format {text, voice, pdf, image, csv} and language {en, hi-Latn (Hinglish), hi-Deva}.",
  "Outbound without a guard verdict cannot be marked sendable.",
  "`test_message_model.py`.",
  "Low.")
t(14, "Export JSON Schemas for the dossier and outbound payload", "P0", "Domain Model", "Must", 1, 0.5, [12], "REQ-13", "D5",
  f"{B}/models/schemas.py, apps/daava/schemas/*.json",
  "Missing.",
  "Machine-checkable structured output.",
  "Generate JSON Schema from the Pydantic models; commit them; test that outputs validate.",
  "`model_json_schema()`; a test fails if committed schema drifts from the model.",
  "Schemas committed; drift test present.",
  "`test_schemas_in_sync.py`.",
  "Low.")
t(15, "SQLite store with append-only audit log", "P0", "Persistence", "Must", 2, 2, [12, 13], "REQ-08, REQ-12", "All",
  f"{B}/store/db.py",
  "Only a `database_url` setting exists.",
  "Claims, messages and audit survive a restart; audit rows cannot be edited.",
  "stdlib `sqlite3`; tables messages, claims (JSON column), approvals, audit (append-only, hash-chained).",
  "Each audit row stores sha256(prev_hash + row); a verify function detects tampering. Fresh DB per test via tmp path.",
  "Round-trip a claim; tampering with an audit row is detected.",
  "`test_store.py`, `test_audit_chain.py`.",
  "Low.")
t(16, "Synthetic SKU catalogue with multilingual aliases", "P0", "Synthetic Data", "Must", 1, 2, [11], "REQ-05", "D1, D2",
  "apps/daava/data/catalogs/skus.csv, data/catalogs/README.md",
  "`data/catalogs/` is empty.",
  "A catalogue where messy names have a right answer.",
  "40–60 SKUs from fictional brands; aliases in English, Hinglish and Devanagari; deliberate near-duplicates (pack sizes, flavours).",
  "Fictional brand names only (no real trademarks or business data — CLAUDE.md rule). Document generation steps.",
  "File loads into `Sku` models with zero errors; >=10 near-duplicate pairs exist.",
  "`test_fixture_catalogue_loads.py`.",
  "Low.")
t(17, "Synthetic scheme circulars (PDF) with ground truth", "P0", "Synthetic Data", "Must", 1, 2, [10, 16], "REQ-02, REQ-04", "D1, D3",
  "apps/daava/data/circulars/*.pdf, *.truth.json, scripts/make_circulars.py",
  "Empty.",
  "Realistic text-layer PDFs whose fields are known exactly.",
  "3–5 circulars (one Hindi/English bilingual), each with a `.truth.json` matching the `Scheme` model.",
  "Generate with a small PDF writer (add `fpdf2` as a dev dependency); keep the generator in the repo so data is reproducible.",
  "Each PDF's truth JSON validates as `Scheme`; text extraction finds every slab number.",
  "`test_circular_fixtures.py`.",
  "Low. Devanagari font embedding may need a bundled OFL font.")
t(18, "Synthetic ERP ledger and invoices with traps", "P0", "Synthetic Data", "Must", 1, 2, [11, 16, 17], "REQ-02, REQ-08", "D1, D3, D4",
  "apps/daava/data/ledgers/*.csv, data/ledgers/README.md",
  "Empty.",
  "History the rules can actually decide on.",
  "Invoice lines, past credit notes and payments for 5–8 fictional retailers; planted traps: an invoice after scheme expiry, a duplicate line, an already-credited line, an ineligible SKU.",
  "CSV columns mirror a generic ERP export [ours]; every trap is listed in the README with the rule it should trigger.",
  "Loads into `InvoiceLine`/`LedgerEntry` with zero errors; each trap documented.",
  "`test_ledger_fixtures.py`.",
  "Low.")
t(19, "Synthetic WhatsApp text messages (EN / Hinglish / Devanagari)", "P0", "Synthetic Data", "Must", 2, 2, [16, 17], "REQ-02, REQ-03", "D2, D3",
  "apps/daava/data/messages/*.jsonl",
  "Empty.",
  "Messy, labelled inbound text in at least two languages.",
  "40–60 messages: id, text, language, expected SKU/party/scheme refs or `ABSTAIN`, expected amounts.",
  "Write by hand plus templated variants; keep labels independent of model output.",
  "Each language has >=12 messages; >=8 are intentionally ambiguous.",
  "`test_message_fixtures.py` (schema + counts).",
  "Medium: small n; report it as such.")
t(20, "Voice-note fixtures", "P1", "Synthetic Data", "Must", 4, 2, [19], "REQ-02, REQ-03", "D2",
  "apps/daava/data/audio/*, data/audio/README.md",
  "Empty. Recording protocol exists at research/pre_december_5/experiments/data/speech/RECORDING_PROTOCOL.md.",
  "Real or clearly labelled synthetic voice notes with reference transcripts.",
  "8–15 clips from consenting team members (Hindi/Hinglish + English) per the protocol; synthetic TTS clips allowed but labelled `synthetic` and reported separately.",
  "Store consent note per clip; no third-party voices.",
  "Every clip has a reference transcript and a consent/synthetic flag.",
  "`test_audio_fixtures.py`.",
  "Medium: depends on team members recording.")
t(21, "Dataset manifest and held-out split", "P0", "Evaluation", "Must", 2, 1, [16, 17, 18, 19], "All", "All",
  "apps/daava/data/MANIFEST.json, scripts/make_manifest.py",
  "No datasets, no split.",
  "Prevent tuning on test data; make every metric reproducible.",
  "Manifest with file sha256, n per split (dev/test), language counts; test split frozen.",
  "Deterministic split by hashed id; thresholds may only be tuned on `dev`.",
  "Manifest regenerates byte-identically; test ids never appear in tuning scripts.",
  "`test_manifest_stable.py`.",
  "Low.")
t(22, "Rule R-101: scheme validity window", "P0", "Financial Engine", "Must", 1, 1, [8, 12], "REQ-08", "D4",
  f"{B}/rules/validity.py",
  "`rules/` holds only a docstring.",
  "Hold claims whose invoice falls outside the scheme window.",
  "Pure function `(invoice_date, scheme) -> RuleResult(pass|hold, code, evidence)`.",
  "IST dates; inclusive bounds per RULES_SPEC.",
  "Boundary days pass; day after `valid_to` -> `R-101_DATE_EXPIRED`.",
  "Parametrised tests from RULES_SPEC worked examples.",
  "Low.")
t(23, "Rule R-102: slab entitlement computation", "P0", "Financial Engine", "Must", 1, 1.5, [8, 12], "REQ-08", "D1",
  f"{B}/rules/slabs.py",
  "Missing.",
  "Exact Decimal entitlement from quantity and slabs.",
  "`compute_slab(qty, slabs) -> (Money, slab_id)`; payout basis per spec.",
  "No floats; single rounding at line total.",
  "Worked examples match to the paisa; qty below first slab -> zero with reason.",
  "Parametrised + randomised (seeded) property checks: monotonic in qty.",
  "Low.")
t(24, "Rule R-103: duplicate claim detection", "P0", "Financial Engine", "Must", 3, 1, [15, 22], "REQ-08", "D4",
  f"{B}/rules/duplicates.py",
  "Missing.",
  "Never pay the same invoice line twice.",
  "Detect same (party, invoice no, sku) already claimed or credited in ledger history/store.",
  "Normalise invoice numbers (strip spaces, case).",
  "Planted duplicate in fixtures is held with `R-103_DUPLICATE`.",
  "`test_rule_duplicates.py`.",
  "Low.")
t(25, "Rule R-104: SKU / region / party eligibility", "P0", "Financial Engine", "Must", 3, 1, [22], "REQ-08", "D4",
  f"{B}/rules/eligibility.py",
  "Missing; ARCHITECTURE's GST rule is out of scope per RULES_SPEC.",
  "Only eligible SKUs and parties earn entitlement.",
  "Check SKU in scheme list, party region/class match.",
  "Return the failing attribute in the reason.",
  "Ineligible SKU fixture -> `R-104_INELIGIBLE` with the attribute named.",
  "`test_rule_eligibility.py`.",
  "Low.")
t(26, "Rule R-105: ledger reconciliation", "P0", "Financial Engine", "Must", 3, 1.5, [24], "REQ-08", "D1, D4",
  f"{B}/rules/reconcile.py",
  "Missing.",
  "Claimed quantity never exceeds invoiced minus already-credited quantity.",
  "Compare claim lines to invoice lines and credit-note history.",
  "Partial fills allowed: approve the reconcilable part, hold the rest.",
  "Over-claim fixture yields a partial entitlement plus a hold line.",
  "`test_rule_reconcile.py`.",
  "Low.")
t(27, "Entitlement calculator (rule orchestration)", "P0", "Financial Engine", "Must", 1, 1.5, [22, 23], "REQ-08, REQ-09", "D1, D4",
  f"{B}/engine/entitlement.py",
  "`engine/` holds only a docstring.",
  "One deterministic function from (claim lines, scheme, ledger) to per-line decisions.",
  "Run rules in a fixed order; collect `RuleResult`s; compute totals; never call a model.",
  "Rules registered in a list so later rules (024–026, 028) plug in without changing callers.",
  "Day-1 slice: circular + ledger + invoice -> entitlement with reason codes and evidence for every line.",
  "`test_entitlement_slice.py` (the Day-1 vertical slice).",
  "Low.")
t(28, "Rule R-106: human-approval policy", "P0", "HITL", "Must", 3, 1, [27], "REQ-12", "D5",
  f"{B}/rules/approval_policy.py",
  "`human_approval_required` flag exists in config; nothing uses it.",
  "Every money-committing decision lands in PENDING_APPROVAL.",
  "Any non-zero entitlement -> PENDING_APPROVAL; above a high-value threshold (config) -> also flagged for senior approver.",
  "No bypass flag in production mode; tests prove the gate.",
  "No code path reaches APPROVED without an approval record.",
  "`test_approval_policy.py`.",
  "Low.")
t(29, "Deterministic explanation builder", "P0", "Financial Engine", "Must", 1, 1.5, [27], "REQ-09", "D1, D4",
  f"{B}/engine/explain.py",
  "Missing.",
  "Every decision explains itself with citations, without an LLM.",
  "Template rationale per reason code, citing scheme clause quote, invoice line and rule id; EN and Hinglish/Hindi variants.",
  "Numbers inserted from `Money` objects only.",
  "Every ClaimLine in the slice has a rationale naming its rule and evidence quote.",
  "`test_explain.py` (numbers in text == numbers in data).",
  "Low.")
# ---------------------------------------------------------------- SIE
t(30, "Bring local SIE up with cached models and record a smoke result", "P0", "SIE", "Must", 1, 3, [], "REQ-01", "All",
  "start_sie_local.sh, scripts/sie_smoke.py, docs/implementation/IMPLEMENTATION_PROGRESS.md",
  "Every local SIE experiment on 2026-11-19 ended BLOCKED (network errors, 900 s load timeouts). The server is not running now. Cached in `.sie-local/hf-cache`: bge-m3, Qwen3-Reranker-0.6B, deberta zero-shot, whisper-large-v3-turbo, gliner_multi_pii-v1, arctic-embed-l-v2, e5-large, mdeberta.",
  "At least one E-level, $0 call per SIE primitive Daava uses (encode, score, extract, transcribe).",
  "Start with `HF_HUB_OFFLINE=1` and the private cache; preload one model at a time with a long timeout; write `sie_smoke.py` that calls each primitive once and records latency.",
  "Keep `SIE_DISK_CACHE_ENABLED=false` and the private cache (CLAUDE.md incident). Use `remote=\"forbid\"`. Record cold- and warm-start latency.",
  "`sie_smoke.py` returns OK for encode (bge-m3) and score (reranker-0.6B) at minimum; results JSON saved with timestamp.",
  "`pytest -m live_local tests/live/test_sie_smoke.py` (skipped by default).",
  "**High — critical-path blocker.** If local SIE cannot serve, REQ-01 fails. Fallback: DECISION-01 (use the free $20 Serverless credits) — needs user approval.")
t(31, "Obtain a local extraction model", "P1", "SIE", "Must", 2, 1, [30], "REQ-01, REQ-04", "D1, D2",
  ".sie-local/hf-cache (not committed)",
  "`fastino/gliner2-large-v1` failed to download (network); not in cache.",
  "An SIE `extract` model available locally.",
  "Download gliner2-large-v1 (or `urchade/gliner_multi-v2.1`) into the private cache.",
  "**Download needs explicit user approval** (file download rule). State model name, source (Hugging Face) and size before downloading.",
  "`sie_smoke.py extract` returns spans for a fixture circular.",
  "Live smoke (opt-in).",
  "Medium: size/network. Fallback: deterministic regex extraction + local LLM (still must keep >=1 SIE use).")
t(32, "Daava SIE client wrapper", "P0", "SIE", "Must", 2, 2, [3, 30], "REQ-01", "All",
  f"{B}/sie/client.py",
  "`sie/` holds only a docstring. `starter_kit/kit/sie.py` already has a budget-guarded, traced client with a fake backend.",
  "One place where Daava touches SIE.",
  "Thin wrapper over `kit.sie` exposing `embed`, `rerank`, `extract`, `transcribe`, `classify`; `remote=\"forbid\"`; per-call trace (model, ms, served_by, credits).",
  "Reuse, don't fork, `kit.sie`. Raise a typed `SieUnavailable` so callers can fall back deterministically.",
  "With fake backend all methods return typed results; with budget 0 + Serverless URL the client refuses.",
  "`test_sie_client.py` (fake backend).",
  "Low.")
t(33, "SIE contract tests (fake + opt-in live)", "P0", "SIE", "Must", 2, 1, [32], "REQ-01", "—",
  f"{B}/tests/test_sie_contract.py, tests/live/",
  "None.",
  "Catch SDK signature drift (dossier snippets use wrong signatures).",
  "Assert request shapes against `sie_sdk` 0.11.1 (`encode(model, [Item], output_types, is_query)`, `extract(model, Item, labels/output_schema)`).",
  "Live tests behind `-m live_local`; never hit Serverless.",
  "Fake-backend tests pass offline; live tests pass when local server is up.",
  "Self.",
  "Low.")
t(34, "Catalogue index: BM25 + bge-m3 dense (RRF)", "P0", "Matching", "Must", 2, 2, [16, 32], "REQ-05", "D1, D2",
  f"{B}/matching/index.py",
  "`kit/retrieval.py` provides `HybridIndex` (BM25, dense, RRF, rerank, explain-why).",
  "Find candidate SKUs/parties for a messy mention across scripts.",
  "Build `HybridIndex` over names + aliases; cache embeddings on disk (data/, git-ignored).",
  "Dense stage optional so BM25-only remains the baseline.",
  "Top-5 contains the right SKU for >= baseline share of dev mentions (measured, not assumed).",
  "`test_index.py` with fake embeddings.",
  "Medium: cross-script (Devanagari) recall unmeasured.")
t(35, "Reranker stage (Qwen3-Reranker-0.6B) and score normalisation", "P1", "Matching", "Should", 2, 1.5, [34], "REQ-05, REQ-06", "D2",
  f"{B}/matching/rerank.py",
  "Reranker cached locally; never run successfully here.",
  "Sharper top-1 and a usable confidence signal.",
  "Rerank top-20; map scores to [0,1] (sigmoid/softmax over candidates) and expose top-1/top-2 margin.",
  "Keep only if ablation (DAAVA-073) shows a gain over BM25+dense.",
  "Returns calibrated-looking scores and margin per mention.",
  "`test_rerank.py` (fake scores), live smoke.",
  "Medium.")
t(36, "Decide the guard model under zero spend (DECISION-02)", "P0", "Messaging/Guard", "Must", 1, 1, [], "REQ-11", "D5",
  "docs/implementation/decisions/GUARD_MODEL.md",
  "Plan uses `Qwen3Guard-Gen-4B`, which is Serverless-only (paid). No free local guard model has been tested.",
  "A guard model that runs every outbound message at $0, or an explicit user decision to spend free credits.",
  "Evaluate options: (a) a guard model via local Ollama (e.g. a Llama-Guard or Qwen3Guard GGUF build — availability U); (b) Qwen3Guard via local SIE if it loads (U); (c) Serverless Qwen3Guard on the free $20 promotional credits (conflicts with the user's zero-spend rule).",
  "Write the options with evidence level; **user decides**. Do not download or call anything paid without approval.",
  "Decision record signed off by the user.",
  "None (decision).",
  "**High.** REQ-11 says \"a guard model\"; a regex filter alone likely does not satisfy it [ours].")
t(37, "Outbound guard (fail-closed)", "P0", "Messaging/Guard", "Must", 4, 2.5, [13, 36], "REQ-11", "D1–D5",
  f"{B}/guard/outbound.py",
  "Missing. Dossier snippet uses a substring check that lets \"Controversial\" through.",
  "No message leaves without a Safe verdict.",
  "Model check (per DECISION-02) + deterministic checks: amounts in text equal dossier amounts, no PII beyond recipient's own, no payment promise without approval id.",
  "Parse verdict strictly: only exact `Safe` passes; parse error, timeout or model down -> block (fail-closed, `outbound_safety_fail_closed`).",
  "Unsafe, Controversial, malformed and timeout cases all block; Safe passes; every verdict logged.",
  "`test_guard.py` with stubbed model outputs incl. injection-shaped text.",
  "High until DECISION-02 resolved.")
# ---------------------------------------------------------------- Ingestion
t(38, "Ingestion router", "P0", "Ingestion", "Must", 2, 1, [13], "REQ-02", "All",
  f"{B}/ingestion/router.py",
  "`ingestion/` holds only a docstring.",
  "Every input lands as an `InboundMessage` with a known format.",
  "Detect by MIME + magic bytes: text, audio (ogg/opus/mp3/wav), PDF, image, CSV; reject others.",
  "Size limits and allow-listed types (security).",
  "Each fixture type routes correctly; an .exe renamed .pdf is rejected.",
  "`test_router.py`.",
  "Low.")
t(39, "Text normaliser: script, numbers, dates", "P0", "Ingestion", "Must", 2, 1.5, [38], "REQ-03, REQ-04", "D2, D3",
  f"{B}/ingestion/normalize.py",
  "`kit.india` has `script_of`, `parse_amount` (lakh/crore/hazaar/Devanagari), `resolve_date`.",
  "Clean, typed numbers and dates from Hinglish and Devanagari text.",
  "Wrap kit functions; tag language (en / hi-Latn / hi-Deva) per message.",
  "Relative dates resolve against message timestamp, not wall clock.",
  "\"60 peti\", \"साठ\", \"12 hazaar\", \"kal\" parse correctly in tests.",
  "`test_normalize.py`.",
  "Low.")
t(40, "PDF ingestion with page and span evidence", "P0", "Ingestion", "Must", 1, 1.5, [12], "REQ-02", "D1, D5",
  f"{B}/ingestion/pdf.py",
  "Missing.",
  "Text from digital PDFs with traceable locations.",
  "`pypdf` text per page; keep char offsets so extracted fields cite page+span; sha256 the file.",
  "Detect no-text-layer PDFs and mark `needs_ocr` instead of guessing.",
  "Fixture circular yields text with page numbers; scanned PDF is flagged, not hallucinated.",
  "`test_pdf_ingest.py`.",
  "Low.")
t(41, "Voice ingestion via local SIE Whisper", "P1", "Ingestion", "Must", 4, 2, [20, 32, 38], "REQ-02, REQ-03", "D2",
  f"{B}/ingestion/voice.py",
  "Whisper-large-v3-turbo cached; local load timed out at 900 s on 2026-11-19.",
  "Voice notes become text with timestamps as evidence.",
  "`transcribe` via SIE; fallback to Kapso-provided transcript when present; store segments.",
  "If ASR is unavailable, mark message `needs_transcript` and ask the human; never invent text.",
  "WER reported on fixture clips (with n and synthetic/real split).",
  "`test_voice.py` (fake backend), live opt-in.",
  "High: local Whisper load reliability. Fallback: Kapso transcript path keeps voice as a format.")
t(42, "Photo / scanned-document ingestion", "P2", "Ingestion", "Could", 5, 2, [38], "REQ-02", "—",
  f"{B}/ingestion/image.py",
  "GLM-OCR is Serverless-only (paid). No local OCR tested.",
  "Optional 4th input format.",
  "Only if DECISION-01 allows or a free local OCR is approved; otherwise keep as documented limitation.",
  "Do not let this block REQ-02: text + voice + PDF + CSV already exceed three formats.",
  "Either working with measured accuracy, or listed as not supported in README.",
  "`test_image.py` if built.",
  "Low (optional).")
t(43, "ERP / ledger CSV ingestion", "P0", "Ingestion", "Must", 1, 1, [11], "REQ-02", "D1",
  f"{B}/ingestion/ledger_csv.py",
  "Missing.",
  "Structured export as an input format.",
  "Parse CSV into `InvoiceLine`/`LedgerEntry` with row-level errors reported, not dropped.",
  "Decimal parsing; reject rows with bad dates/amounts with row numbers.",
  "Fixture ledger imports fully; a corrupted row reports its line number.",
  "`test_ledger_csv.py`.",
  "Low.")
t(44, "Scheme-circular field extraction", "P0", "Extraction", "Must", 2, 3, [17, 31, 32, 40], "REQ-04", "D1",
  f"{B}/extraction/circular.py",
  "Missing.",
  "PDF circular -> `Scheme` with evidence for each field.",
  "Deterministic first pass (regex for dates, ₹ amounts, slab tables) + SIE `extract` for SKU/brand/region mentions; local LLM only as a last-resort fallback.",
  "Every extracted value must be found verbatim (after normalisation) in the source span (verifier DAAVA-046).",
  "Field-level F1 on circular fixtures reported with n; all slab numbers exact.",
  "`test_extract_circular.py` against truth JSON.",
  "Medium.")
t(45, "Claim-message field extraction", "P0", "Extraction", "Must", 2, 2.5, [19, 32, 39], "REQ-04", "D1–D3",
  f"{B}/extraction/message.py",
  "Missing.",
  "Text/voice transcript -> typed claim request (party, SKU mentions, qty, invoice refs, dates).",
  "Normaliser for numbers/dates + SIE extract for entity mentions; mentions passed to matching, never resolved here.",
  "Keep raw mention strings for the abstention question.",
  "Per-field F1 per language on dev set, reported with n.",
  "`test_extract_message.py`.",
  "Medium: Hinglish entity recall unknown.")
t(46, "Extraction verifier", "P0", "Extraction", "Must", 2, 1, [44, 45], "REQ-04", "All",
  f"{B}/extraction/verify.py",
  "`kit.agent` supports verifiers; none for Daava.",
  "Drop any value the source does not contain.",
  "Check each value appears in its cited span; arithmetic consistency (qty × rate = total where stated); dates parse.",
  "Failures mark the field `unverified` and route to clarification, never silently fixed.",
  "A planted hallucinated amount is rejected.",
  "`test_extract_verify.py`.",
  "Low.")
t(47, "SKU matcher with confidence", "P0", "Matching", "Must", 2, 2, [34, 45], "REQ-05, REQ-06", "D1, D2",
  f"{B}/matching/sku.py",
  "Missing.",
  "Messy product mention -> catalogue SKU + confidence + why.",
  "Exact alias hit first; else hybrid retrieval (+ rerank when kept); return top-k with scores and the matched alias/evidence.",
  "Never return a single answer without a score.",
  "Dev-set top-1 accuracy and coverage reported per language.",
  "`test_match_sku.py`.",
  "Medium.")
t(48, "Party / retailer matcher", "P1", "Matching", "Must", 3, 1.5, [34], "REQ-05, REQ-06", "D2",
  f"{B}/matching/party.py",
  "Missing.",
  "\"Gupta ji ki dukaan\" -> right retailer, or abstain.",
  "Fuzzy name + phone/GSTIN (fictional) exact keys outrank fuzzy text.",
  "Same confidence/margin contract as SKU matcher.",
  "Dev-set accuracy reported.",
  "`test_match_party.py`.",
  "Low.")
t(49, "Scheme resolver", "P1", "Matching", "Must", 3, 1, [44, 47], "REQ-05", "D1",
  f"{B}/matching/scheme.py",
  "Missing.",
  "Which circular does this claim belong to?",
  "Filter by SKU eligibility and date overlap, then rank; abstain on ties.",
  "Deterministic filter before any model.",
  "Correct scheme on all 5 demo cases; tie -> abstain.",
  "`test_match_scheme.py`.",
  "Low.")
t(50, "Abstention policy", "P0", "Matching", "Must", 3, 1.5, [47], "REQ-07", "D3",
  f"{B}/matching/abstain.py",
  "Docs disagree: margin 0.10 (PROJECT_DECISION) vs 0.15 (ARCHITECTURE); threshold 0.75 untested.",
  "Ask instead of guessing.",
  "`decide(candidates) -> Match | Abstain(question_options)` using threshold + top-1/top-2 margin from config, values set by DAAVA-051.",
  "Abstain also on missing mandatory fields and on unverified extraction.",
  "Ambiguous demo case -> NEEDS_CLARIFICATION with top-2 options; clear cases match.",
  "`test_abstain.py`.",
  "Low.")
t(51, "Calibrate thresholds on the dev split", "P1", "Evaluation", "Should", 3, 1.5, [21, 50], "REQ-06, REQ-07", "D3",
  "scripts/calibrate_abstention.py, evals/results/",
  "No calibration data.",
  "Thresholds chosen from data, not from docs.",
  "Sweep threshold/margin on dev; pick by precision-at-coverage target stated in advance; save curve JSON.",
  "Never touch the test split.",
  "Results JSON with n, chosen values, precision and coverage; config updated.",
  "Script is deterministic (seeded).",
  "Medium: tiny n — report as indicative only.")
t(52, "Matching baseline vs model ablation", "P1", "Evaluation", "Must", 6, 1.5, [35, 47, 71], "REQ-01, REQ-05", "—",
  "evals/matching_ablation.py",
  "Phase-3 baseline: BM25 NDCG@5 0.716 on 36 fictional docs (different task).",
  "Keep only SIE models that beat the deterministic baseline (CLAUDE.md rule).",
  "BM25-only vs +bge-m3 vs +reranker on the frozen test split; per language.",
  "Use `kit.evals.ablation`; report n and caveat.",
  "Table committed; any model that does not beat baseline is switched off in config.",
  "Self.",
  "Medium: if no model beats BM25, SIE use shifts to ASR/extract/guard (still REQ-01).")
# ---------------------------------------------------------------- Agent
t(53, "Register Daava tools", "P0", "Agent", "Must", 3, 2, [27, 44, 45, 47, 50], "REQ-05, REQ-08", "All",
  f"{B}/agent/tools.py",
  "`kit.tools` provides `@reg.tool` typed tools.",
  "The planner acts only through typed, validated tools.",
  "Tools: ingest, extract_circular, extract_message, match_sku, match_party, resolve_scheme, compute_entitlement, build_dossier, draft_reply, request_approval.",
  "No tool sends messages or commits money; those go through guard + approval.",
  "Each tool validates input/output types; errors return `is_error`.",
  "`test_agent_tools.py`.",
  "Low.")
t(54, "Planner: local Ollama + scripted fallback", "P0", "Agent", "Must", 3, 2, [53], "—", "All",
  f"{B}/agent/planner.py",
  "`kit.llm.LocalPlanner` (Ollama, $0) and `ScriptedPlanner` exist. Ollama lists `qwen3.5:2b`, `gemma4:e2b` (`gemma-4-e4b-it` not in `ollama list`).",
  "Free planning with a deterministic offline fallback for demo safety.",
  "System prompt from the official Track 1 wording; planner selects tools; scripted plan per demo case for fallback.",
  "LLM never computes money or dates (kit rule). Model chosen by eval, not by feel.",
  "End-to-end run with `KIT_PLANNER=scripted` and with `local` both produce a valid dossier on case 1.",
  "`test_planner_scripted.py`; local run recorded as E with n.",
  "Medium: 2B models skip optional tools — keep checks in verifiers.")
t(55, "Agent verifiers", "P0", "Agent", "Must", 3, 1.5, [53], "REQ-04, REQ-08, REQ-10, REQ-12", "All",
  f"{B}/agent/verifiers.py",
  "`kit.agent` runs verifiers and one repair turn.",
  "The agent cannot finish with a wrong or unsafe result.",
  "Verifiers: totals recomputed equal; every line has evidence; reply language == inbound language; no APPROVED without approval record; no outbound without guard verdict.",
  "Failure after repair turn -> ON_HOLD for a human, not success.",
  "Each verifier has a failing fixture that it catches.",
  "`test_verifiers.py`.",
  "Low.")
t(56, "Claim pipeline orchestration", "P0", "Agent", "Must", 3, 2.5, [15, 28, 29, 54, 55], "REQ-02…REQ-13", "All",
  f"{B}/engine/pipeline.py",
  "Missing.",
  "Inbound message -> finished claim ready for approval, with trace.",
  "Deterministic spine: ingest -> extract -> verify -> match/abstain -> rules -> dossier -> reply draft -> guard -> approval queue; planner used for intent and clarification turns.",
  "Every step writes an audit row; idempotent on message id.",
  "Case 1 runs end-to-end from fixture to PENDING_APPROVAL with dossier and guarded reply.",
  "`test_pipeline_case1.py`.",
  "Medium.")
t(57, "Clarification loop", "P1", "Agent", "Must", 4, 2, [50, 56, 59], "REQ-07, REQ-10", "D3",
  f"{B}/engine/clarify.py",
  "Missing.",
  "Ask a specific question, then resume the same claim on the answer.",
  "Question lists top-2 options in the sender's language; reply mapped back to the pending claim (conversation state in store).",
  "Timeout -> stays NEEDS_CLARIFICATION; never auto-picks.",
  "Ambiguous case resolves after a fixture reply and continues to PENDING_APPROVAL.",
  "`test_clarify.py`.",
  "Medium.")
t(58, "Claim dossier builder", "P0", "Financial Engine", "Must", 1, 1.5, [14, 27, 29], "REQ-13", "D1, D5",
  f"{B}/engine/dossier.py",
  "Missing.",
  "One JSON artefact a distributor accountant can verify.",
  "Dossier = claim, lines, decisions, reason codes, rationale, evidence refs (doc sha256, page, span, quote), totals, status, audit pointer.",
  "Validate against committed schema before returning.",
  "Day-1 slice outputs a schema-valid dossier whose totals match engine output.",
  "`test_dossier.py`.",
  "Low.")
# ---------------------------------------------------------------- Messaging
t(59, "Reply in the sender's language", "P0", "Messaging/Guard", "Must", 4, 2, [13, 29], "REQ-06, REQ-10", "D1–D5",
  f"{B}/messaging/reply.py",
  "Missing.",
  "Answer in English, Hinglish or Devanagari Hindi as the sender wrote.",
  "Deterministic templates per status × language with numbers injected from data; optional local-LLM rephrase that the guard and number-verifier must re-check.",
  "Language detection from DAAVA-039; Hinglish uses Latin script.",
  "Each demo case reply is in the inbound language and contains exactly the dossier numbers.",
  "`test_reply_language.py`.",
  "Low.")
t(60, "Kapso webhook receiver (mock-first)", "P1", "Messaging/Kapso", "Should", 4, 1.5, [38, 64], "REQ-02", "D2",
  f"{B}/api/webhooks.py",
  "`kit.mocks` has `verify_signature`, `parse_webhook`, `Deduper`, `fake_kapso_event`; local mock harness verified 11/11 earlier.",
  "Accept WhatsApp events safely.",
  "HMAC-SHA256 of raw body vs `X-Webhook-Signature`; dedupe `X-Idempotency-Key`; handle batch envelope; return 2xx fast.",
  "Reject when `KAPSO_WEBHOOK_SECRET` is empty (it is empty today).",
  "Bad signature -> 401; replay -> processed once; batch of 3 -> 3 messages.",
  "`test_webhook.py`.",
  "Low.")
t(61, "Outbound sender with dry-run default", "P1", "Messaging/Kapso", "Should", 4, 1.5, [37, 63], "REQ-10, REQ-11, REQ-12", "All",
  f"{B}/messaging/sender.py",
  "Missing. Live Kapso keys exist in the git-ignored `.env`.",
  "Nothing reaches a real phone during build or demo unless deliberately enabled.",
  "Mock sender by default (writes to outbox table); live mode requires `DAAVA_LIVE_SEND=1` + sandbox number allow-list + guard Safe + approval id when money is mentioned.",
  "No live sends in tests or audit; live mode only with explicit user approval at the time.",
  "Default config never performs network sends (asserted by test with network blocked).",
  "`test_sender_dry_run.py`.",
  "Medium: accidental live send — mitigated by default-off + allow-list.")
t(62, "Kapso media handling (mock)", "P2", "Messaging/Kapso", "Could", 5, 1, [41, 60], "REQ-02", "D2",
  f"{B}/messaging/media.py",
  "Media URLs expire after ~5 min (dossier/D).",
  "Fetch voice media promptly or use the provided transcript.",
  "Download within window (mocked), hash and store; prefer `kapso.transcript` when present.",
  "Expired URL -> ask sender to resend; never fail silently.",
  "Mocked expired-URL path produces a resend request.",
  "`test_media.py`.",
  "Low.")
# ---------------------------------------------------------------- HITL / API
t(63, "Approval gate integration", "P0", "HITL", "Must", 3, 1.5, [15, 28], "REQ-12", "D5",
  f"{B}/hitl/approvals.py",
  "`kit.approvals.ApprovalGate` (request -> approve/reject -> execute; audited; no double execution).",
  "Money moves only after a named human approves.",
  "Wrap ApprovalGate with store persistence; record approver, time, reason; execution = mark APPROVED + create debit-note record (mock).",
  "Double approve is idempotent; reject requires reason.",
  "High-value demo case stays PENDING_APPROVAL until approved via API.",
  "`test_approvals.py`.",
  "Low.")
t(64, "FastAPI application", "P0", "API", "Must", 4, 2, [56, 63], "REQ-13", "All",
  f"{B}/api/app.py",
  "`api/` holds only a docstring.",
  "HTTP surface for UI, webhooks and demo.",
  "Endpoints: POST /api/inbound, GET /api/claims, GET /api/claims/{id}, POST /api/approvals/{id}/approve|reject, GET /api/claims/{id}/trace, POST /webhooks/kapso, GET /health.",
  "Bind 127.0.0.1; request size limits; Pydantic I/O.",
  "OpenAPI lists all endpoints; case 1 runs via HTTP.",
  "`test_api.py` with TestClient.",
  "Low.")
t(65, "Trace and audit export", "P1", "Observability", "Must", 4, 1, [15, 56], "REQ-09, REQ-13", "All",
  f"{B}/engine/trace.py",
  "`kit.telemetry` Trace records ms, $, model, served_by.",
  "Show exactly what the agent did, step by step.",
  "Persist trace per claim; export JSON; redact PII in logs via `kit.india` redaction.",
  "credits field always recorded (0 on local).",
  "Trace for case 1 lists each step with model and latency.",
  "`test_trace.py`.",
  "Low.")
# ---------------------------------------------------------------- UI
t(66, "Decide UI stack (DECISION-04)", "P1", "Frontend", "Must", 1, 0.5, [], "—", "All",
  "docs/implementation/decisions/UI_STACK.md",
  "`apps/daava/frontend/src/` is empty; plan says Next.js; starter_kit has a working single-file trace UI.",
  "Pick the smallest UI that shows the demo well.",
  "Recommendation [ours]: single-file HTML + vanilla JS served by FastAPI (no npm build). Next.js only if the team has spare capacity.",
  "Team signs off.",
  "Decision recorded.",
  "None.",
  "Low.")
t(67, "Claims inbox and dossier view", "P1", "Frontend", "Must", 5, 3, [64, 66], "REQ-06, REQ-09, REQ-13", "All",
  "apps/daava/frontend/ (per DECISION-04)",
  "Empty.",
  "An accountant sees each claim with evidence beside every number.",
  "List with status chips; detail shows lines, confidence, reason codes, rationale, evidence quotes with page refs, reply text, guard verdict.",
  "Render data from API only; no hard-coded demo values.",
  "All 5 demo cases display correctly from live API data.",
  "Manual walkthrough checklist + one smoke test that the page loads.",
  "Low.")
t(68, "Approval console", "P1", "Frontend", "Must", 5, 1.5, [63, 67], "REQ-12", "D5",
  "apps/daava/frontend/",
  "Empty.",
  "Approve/reject with reason; money locked until then.",
  "Buttons call approval endpoints; show approver and timestamp; disable after action.",
  "Visible \"money locked\" state for PENDING_APPROVAL.",
  "Approving the high-value case moves it to APPROVED and records approver.",
  "API test + manual check.",
  "Low.")
t(69, "Trace timeline view", "P2", "Frontend", "Should", 5, 1.5, [65, 67], "REQ-01, REQ-09", "All",
  "apps/daava/frontend/",
  "starter_kit `app/static/index.html` already renders traces.",
  "Show judges each SIE call and rule decision.",
  "Port the starter_kit timeline to claim traces.",
  "Show model name, latency, served_by.",
  "Timeline renders for case 1.",
  "Manual.",
  "Low.")
t(70, "Demo control panel and reset", "P1", "Demo", "Should", 5, 1.5, [64], "—", "All",
  f"{B}/api/demo.py, frontend",
  "None.",
  "Repeatable demo from a clean state.",
  "Endpoint/script to reset DB and replay the 5 fixture inputs; scripted-planner toggle.",
  "Disabled unless `DAAVA_ENV=development`.",
  "Reset + replay yields identical dossiers twice in a row.",
  "`test_demo_reset_deterministic.py`.",
  "Low.")
# ---------------------------------------------------------------- Evaluation
t(71, "Evaluation harness", "P0", "Evaluation", "Must", 6, 2, [21, 56], "All", "All",
  "evals/run_evals.py, evals/results/",
  "`kit.evals` provides run_eval/ablation/to_markdown (n, per-language, p50/p95, $/item, caveat). docs/evals/ is empty.",
  "Every metric in README comes from a script and a stated n.",
  "Suites: extraction F1, matching top-1 + abstain precision/coverage, rule decisions exact-match, end-to-end status/total match, guard block rate on adversarial set.",
  "Run on frozen test split; save JSON with git SHA and dataset hashes.",
  "One command produces all tables; results JSON committed.",
  "Self + `test_eval_harness_smoke.py`.",
  "Low.")
t(72, "Run end-to-end evaluation and record results", "P0", "Evaluation", "Must", 6, 1.5, [71], "All", "All",
  "evals/results/*.json, docs/implementation/IMPLEMENTATION_PROGRESS.md",
  "No results exist.",
  "Honest measured numbers, failures included.",
  "Run harness; paste `to_markdown()` tables with n, per-language rows and caveats.",
  "Report failures and abstentions as they are.",
  "Results committed; numbers in README match JSON.",
  "None extra.",
  "Medium: numbers may be unflattering — report anyway.")
t(73, "Ablation report: with vs without each SIE model", "P1", "Evaluation", "Must", 6, 1, [52, 72], "REQ-01", "—",
  "evals/results/ablation.json",
  "None.",
  "Show what SIE adds, per model.",
  "Use `kit.evals.ablation` across embed/rerank/extract/ASR toggles.",
  "Disable models that lose; document.",
  "Table with deltas and n committed.",
  "None extra.",
  "Medium.")
t(74, "Latency and cold-start measurement", "P2", "Evaluation", "Should", 6, 1, [72], "—", "—",
  "evals/results/latency.json",
  "None.",
  "Know demo timing risk.",
  "p50/p95 per step warm, plus first-call cold start per model.",
  "Local hardware stated (Apple MPS).",
  "Numbers recorded with hardware note.",
  "None.",
  "Low.")
# ---------------------------------------------------------------- Demo / docs / submission
t(75, "Five demo-case fixtures and end-to-end tests", "P0", "Demo", "Must", 6, 2, [7, 56, 57, 59, 63], "D1–D5", "D1–D5",
  "apps/daava/data/demo/, tests/e2e/test_demo_cases.py",
  "No fixtures.",
  "The five official demo bullets are reproducible tests.",
  "Inputs per DEMO_CASES_SPEC; tests assert status, reason codes, language and that totals equal the rule engine's output on fixture data.",
  "Expected values derived from fixtures, not typed into app code (no hard-coded demo results).",
  "All 5 pass in scripted mode; local-model mode run recorded.",
  "Self.",
  "Medium.")
t(76, "README with the mandatory four lines", "P0", "Documentation", "Must", 7, 2, [72, 75], "README rule", "D6",
  "apps/daava/README.md (and repo README pointer)",
  "No README for Daava; repo has no root README.",
  "Meet the mandatory README structure and explain honestly.",
  "First four lines exactly: Workflow / Input / Action / Proof. Then run steps, architecture, SIE models used, measured results with n, limitations, zero-spend setup.",
  "Copy format verbatim from the official text.",
  "First four lines match the required labels; all numbers link to result JSON.",
  "`test_readme_header.py` checks the first four line prefixes.",
  "Low.")
t(77, "\"What already exists\" competitor statement", "P1", "Documentation", "Must", 7, 1, [76], "D6", "D6",
  "apps/daava/README.md#what-already-exists",
  "PROJECT_DECISION names Enable and Flintfox; WINNING_STRATEGY names VipraTech, Wipro Promax, Bizom, BeatRoute; market statistics unsourced.",
  "Name the closest product and what Daava handles that it doesn't, with sources.",
  "Pick one closest product; cite its public page; list concrete differences (WhatsApp/voice/Hinglish inputs, distributor-side evidence dossier).",
  "Every claim gets a URL in 12_SOURCE_REGISTER.md; drop unsourced statistics.",
  "Section present with URLs; no unsourced numbers.",
  "Review.",
  "Low.")
t(78, "Recorded demo fallback", "P0", "Demo", "Must", 7, 1.5, [70, 75], "D1–D6", "All",
  "demo/recording/, docs/DEMO_SCRIPT.md (append)",
  "DEMO_SCRIPT exists; no recording.",
  "A demo that survives a model or network failure.",
  "Record a run in scripted mode (and one in local mode if stable); label which is which.",
  "No editing that changes results.",
  "Video file + note stating mode, date, commit SHA.",
  "None.",
  "Low.")
t(79, "Security hardening pass", "P0", "Security/Config", "Must", 5, 2, [60, 61, 64], "—", "—",
  f"{B}/api/, {B}/ingestion/",
  "Not started beyond config masking.",
  "No obvious hole in a judged demo.",
  "Localhost bind, upload size/type limits, path traversal checks, PII redaction in logs, no secrets in logs/traces, prompt-injection fixtures hit the guard, dependency pin review.",
  "Run DAAVA-005 scanner; grep logs from a full demo run for key prefixes and fixture Aadhaar numbers.",
  "Checklist in SECURITY_AUDIT.md all ticked with evidence.",
  "`test_security_limits.py`, `test_logs_redacted.py`.",
  "Low.")
t(80, "Submission verification", "P0", "Submission", "Must", 7, 2, [72, 76, 77, 78, 79], "All", "All",
  "docs/implementation/REQUIREMENT_IMPLEMENTATION_MATRIX.md, submission zip",
  "—",
  "Submit only what is proven.",
  "Re-run `check.sh` and evals on a clean clone; update the requirement matrix with evidence levels; build zip excluding `.env`, `.sie-local`, caches.",
  "Every REQ row points to code + test + result; any row still U is stated as a limitation.",
  "Clean-clone run passes; zip contains no secret (scanner); deadline met (2026-12-07).",
  "Full suite.",
  "Medium: time pressure.")

# ---------------------------------------------------------------- validation
ids = {x["id"]: x for x in T}
assert len(ids) == len(T) == 80, len(T)
for x in T:
    for d in x["deps"]:
        assert d in ids, (x["id"], d)
        assert ids[d]["day"] <= x["day"], (x["id"], d, ids[d]["day"], x["day"])
# cycle check + longest path (by hours)
order, seen, tmp = [], set(), set()
def visit(i):
    if i in seen: return
    assert i not in tmp, "cycle " + i
    tmp.add(i)
    for d in ids[i]["deps"]: visit(d)
    tmp.discard(i); seen.add(i); order.append(i)
for i in ids: visit(i)
best, prev = {}, {}
for i in order:
    c = max(((best[d], d) for d in ids[i]["deps"]), default=(0, None))
    best[i] = c[0] + ids[i]["hrs"]; prev[i] = c[1]
end = max(best, key=best.get)
path = []
while end: path.append(end); end = prev[end]
path.reverse()
dependents = collections.defaultdict(list)
for x in T:
    for d in x["deps"]: dependents[d].append(x["id"])

DOD = ("Acceptance criteria met; listed tests added and `scripts/check.sh` green; no paid call, live send or secret in output; "
       "IMPLEMENTATION_PROGRESS.md updated with evidence level (E/D/U) and the command that proves it; NEXT_TASK.md advanced.")

# ---------------------------------------------------------------- TASK_BACKLOG.md
L = ["# Daava task backlog (DAAVA-001 … DAAVA-080)", "",
     "Generated 2026-11-30 from one task table (`docs/implementation/tools/gen_backlog.py`; edit the table there and re-run). Audit baseline: commit `9d28fb4`.",
     "", "Legend: Priority P0 = critical for a valid submission, P1 = strongly needed, P2 = optional. MoSCoW in the summary table. "
     "Effort is focused engineering hours for one person. Requirement IDs follow `docs/REQUIREMENTS_TRACEABILITY.md` (REQ-01…REQ-13) and demo bullets D1–D6 (see REQUIREMENT_IMPLEMENTATION_MATRIX.md).",
     "", "**Zero-spend constraint applies to every task** (CLAUDE.md, user rule 2026-11-19): local SIE on 127.0.0.1:8090, Ollama planner, no Anthropic/OpenAI/Serverless calls, no live WhatsApp sends.",
     "", "**Standard definition of done (applies to every task):** " + DOD, "",
     "## Summary", "", "| ID | Title | Pri | MoSCoW | Workstream | Day | h | Depends on | Req |", "|---|---|---|---|---|---|---|---|---|"]
for x in T:
    L.append(f"| {x['id']} | {x['title']} | {x['prio']} | {x['mos']} | {x['ws']} | {x['day']} | {x['hrs']} | {', '.join(d[-3:] for d in x['deps']) or '—'} | {x['req']} |")
tot = sum(x["hrs"] for x in T)
L += ["", f"Total estimated effort: **{tot:.0f} h** (~{tot/7:.0f} h/day across the team for 7 days).", ""]
for x in T:
    L += [f"## {x['id']} — {x['title']}", "",
          f"- **Priority:** {x['prio']} · **MoSCoW:** {x['mos']} · **Workstream:** {x['ws']} · **Planned day:** {x['day']} · **Estimated effort:** {x['hrs']} h",
          f"- **Objective:** {x['objective']}",
          f"- **Current state (verified 2026-11-30):** {x['current']}",
          f"- **Required change:** {x['change']}",
          f"- **Files / modules:** `{x['files']}`" if '`' not in x['files'] else f"- **Files / modules:** {x['files']}",
          f"- **Dependencies:** {', '.join(x['deps']) or 'none'}" + (f" · **Unblocks:** {', '.join(dependents[x['id']])}" if dependents[x['id']] else ""),
          f"- **Implementation instructions:** {x['instr']}",
          f"- **Acceptance criteria:** {x['accept']}",
          f"- **Tests required:** {x['tests']}",
          f"- **Definition of done:** standard DoD (top of file) + acceptance criteria above.",
          f"- **Risk:** {x['risk']}",
          f"- **Official requirement mapping:** {x['req']}",
          f"- **Demo relevance:** {x['demo']}", ""]
(OUT / "TASK_BACKLOG.md").write_text("\n".join(L))

# ---------------------------------------------------------------- TASK_DEPENDENCIES.md
D = ["# Task dependencies", "", "Generated from the same table as TASK_BACKLOG.md. Checked by the generator: all 80 ids unique, every dependency exists, "
     "no cycles, and no task is scheduled before a task it depends on.", "",
     "## Critical path (longest chain by estimated hours)", "",
     " → ".join(path), "", f"Length: **{best[path[-1]]:.1f} h** of strictly sequential work. Anything on this chain that slips moves the deadline; everything else has slack.", "",
     "Critical blockers outside the chain but gating Musts: **DAAVA-030** (local SIE must serve, else REQ-01 fails), **DAAVA-036** (guard-model decision, else REQ-11 fails), **DAAVA-031** (model download approval).", "",
     "## Dependency matrix", "", "| Task | Day | Depends on | Unblocks |", "|---|---|---|---|"]
for x in T:
    D.append(f"| {x['id']} | {x['day']} | {', '.join(x['deps']) or '—'} | {', '.join(dependents[x['id']]) or '—'} |")
D += ["", "## Graph (Mermaid)", "", "Colour = planned day.", "", "```mermaid", "flowchart LR"]
for d in range(1, 8):
    D.append(f"  subgraph Day{d}[Day {d}]")
    for x in T:
        if x["day"] == d:
            D.append(f"    T{x['n']:03d}[\"{x['n']:03d} {x['title'][:34].replace(chr(34), '')}\"]")
    D.append("  end")
for x in T:
    for d in x["deps"]:
        D.append(f"  T{d[-3:]} --> T{x['n']:03d}")
D.append("  classDef crit fill:#fde2e2,stroke:#c0392b,stroke-width:2px")
D.append("  class " + ",".join("T" + p[-3:] for p in path) + " crit")
D += ["```", "", "## MoSCoW", ""]
for m in ["Must", "Should", "Could"]:
    xs = [x for x in T if x["mos"] == m]
    D.append(f"- **{m} ({len(xs)}, {sum(x['hrs'] for x in xs):.0f} h):** " + ", ".join(x["id"][-3:] for x in xs))
D += ["- **Won't (this submission):** live production WhatsApp number; Serverless-only models (GLM-OCR, Hy-MT2, GLiNER2.5-Decide, Qwen3Guard) unless DECISION-01 changes; direct Tally/ERP connectors; payment execution; multi-tenant auth.", ""]
(OUT / "TASK_DEPENDENCIES.md").write_text("\n".join(D))

# machine-readable copy for the roadmap writer
import json
pass
print("ok", len(T), "tasks", tot, "h; critical path", " -> ".join(p[-3:] for p in path), best[path[-1]])
