# Superlinked Ecosystem Opportunity

Sources: cookbook `CONTRIBUTING.md`, `AGENTS.md`, `LICENSE` (Apache-2.0), root `README.md`, `why_sie/` (local clone pulled 2026-11-17; https://github.com/superlinked/cookbook). We do not assume Superlinked will adopt anything.

## Four levels of contribution
| Level | What it is | Bar | Example from our candidates |
|---|---|---|---|
| 1. Product powered by SIE | Our hackathon app | Works, demo, honest metrics | Any finalist |
| 2. Cookbook recipe | One folder: `recipe.py`, `README.md`, `rules.yaml`, `data/`, own `pyproject.toml` + `uv.lock`, Python 3.12, `make_client()` with `SIEClient`; rules and model names in YAML; synthetic or redistributable data with source + license; `## Try another model` with one tested swap; `## Run it using SIE Cluster or SIE Local` table; optional `agent.py` (Claude, `ANTHROPIC_API_KEY`) that imports the workflow and doesn't change its results; `selfcheck.py` with offline asserts; ruff + `mypy --strict`; Conventional Commits; **open an issue first for large recipes** | High but well defined | N1 → `finance/reconcile_counterparty_statement`; E6 → `security/find_pii_in_app_logs` |
| 3. Integration / tooling | e.g., a small open-source library or an MCP tool around SIE | Your own repo; link from cookbook later if accepted | A tiny `sie-telemetry` wrapper recording served_by, latency and estimated cost (we need it anyway) |
| 4. Platform capability proposal | An issue in `superlinked/sie` describing a gap with evidence | Evidence from our measurements | e.g., public per-call usage for extract/audio (docs say it isn't returned), or a Hinglish evaluation set for the catalogue |

## Constraints that shape a cookbook extraction
- **"Recipes run live only: no recorded responses, replay mode, eval sets or scorecards in this repository."** Our hackathon product will have a replay cache and an eval harness. Those stay in *our* repo. The cookbook version must be a live-only slice.
- **"Never import from another recipe"**: the recipe must be self-contained.
- **"When a model's output drifts from what a README states, report the difference; do not tune rules to hide it."** This is the culture judges from Superlinked will likely respect (H5).
- Measurements (latency, throughput) belong only in `why_sie/`.

## Gaps in the cookbook relevant to us (from iteration-1 inventory + today's tree)
- No recipe for India-specific documents, Hindi/Hinglish, two-party reconciliation, or runtime PII discovery in application telemetry. (`security/` exists, e.g., `triage_reported_phishing`.)
- No recipe that *chooses between models* on the user's own data (E9). The cookbook's "Try another model" sections are manual swaps.

## Per-finalist reuse assessment
| Candidate | Reusable reference after the hackathon? | Shape | Effort after the event |
|---|---|---|---|
| N1 Milaan | Yes | Cookbook recipe (workflow: match + explain with evidence) + `agent.py` for hypothesis loop | Medium |
| E6 PII Leak Plumber | Yes, strongest | Recipe "find personal data your app writes to logs" + standalone OSS tool | Medium |
| E10 Drift Sentinel | Yes, as tooling for the cookbook itself | GitHub Action in our repo; propose via issue | Low-medium |
| E9 Model Migration | Yes | A `why_sie/`-style measurement recipe or a separate tool; it produces numbers, so it can't be a normal recipe | Medium |
| E2 Flake Fixer | Weak fit (not SIE-centred) | Own repo | — |

## Strongest long-term ecosystem opportunity
**E6 as a cookbook `security/` recipe plus a standalone open-source tool.** It showcases a Superlinked-branded model (`superlinked/pii-redact`), it is useful outside India while adding Indian identifier coverage, and it maps cleanly onto the recipe format (workflow + optional `agent.py`). The runner-up is a Level-4 contribution: a small **Hinglish/Indian-business evaluation set** with our measured results, submitted as an issue. It is cheap for us and new information for them.
