# Audit of the First Iteration

Date: 2026-11-17. Scope: all 31 Markdown files under `research/` (excluding `_sources/` and this folder). Iteration-1 files are left unchanged; corrections live here.

Method: I re-read the decision, ranking, catalog, competitor and judge files, then checked their load-bearing claims against sources fetched again today: the Superlinked model catalogue, docs dump, cookbook repo, Luma page, Kapso docs, and the Tagaada/OrderDak and CI-vendor sites.

## 1. Findings worth keeping
| # | Finding | Where | Why it holds |
|---|---|---|---|
| K1 | Organizers want agents, not wrappers; SIE used "meaningfully"; originality relative to the cookbook | 01_HACKATHON_INTELLIGENCE | Luma text re-read today; unchanged |
| K2 | Problem statements, requirements and **evaluation criteria** arrive Dec 5; current tracks are previews | 02_RULES R2/R3 | Luma still says "early track previews, not the final problem statements" |
| K3 | Three-layer split: frontier planner + SIE perception/ranking/guardrails + deterministic Python core | decision/01, cookbook/03 | Matches Track 2 wording and the cookbook's own `agent.py` pattern (AGENTS.md) |
| K4 | Cookbook patterns: Decide-then-extract, abstain on low margin, substring verification, PII boundary, guard before actions | cookbook/03 | Re-confirmed in `personal/turn_messages_into_actions/recipe.py` (Decide `choice` schema with per-label probabilities; window max-merge) |
| K5 | Serverless cold starts are a live-demo risk | superlinked/09 | Docs now describe **SIE Relay** for cold starts (see U3 below), so the risk still holds but has changed |
| K6 | The deciding Track-1 risk is Indic/Hinglish quality, which is untested | decision/01 | Still untested: no `SIE_API_KEY` in this environment |
| K7 | Our scoring framework is ours, not official | ideation/04 | Still true |
| K8 | The MSME delayed-payments problem is large and well documented | market/01 | Sources unchanged. Whether the problem is *unsolved* is the part that changed (see Q1) |

## 2. Incorrect or questionable conclusions
| # | Iteration-1 claim | Status now | Evidence | Consequence |
|---|---|---|---|---|
| Q1 | "The cookbook has no … credit-terms recipe", treated as evidence that Hisaab's **market** is open | **Questionable**: the cookbook gap is real, but the *market* is not open | Tagaada / OrderDak Collections (Surge Software) advertises invoice import, Hindi/Hinglish reminders, AI reading of replies into promise / dispute / payment claim, TDS-aware bank matching, MSMED interest and Samadhaan packs. Sources: https://www.surgesoftware.co.in/products/tagaada, https://tagaada.com | Original Hisaab originality drops from 9 to about 4 (competitors/01) |
| Q2 | `BAAI/bge-reranker-v2-m3` as the primary Track-1 reranker | **Wrong for Serverless** | Catalogue (superlinked.com/models, accessed 2026-11-17) lists it as "Run in your cloud", with no Serverless price. Docs "Choosing a Model" still recommends it, so docs and catalogue disagree | Use `Qwen/Qwen3-Reranker-4B` (Serverless) or `BAAI/bge-m3` in score mode (Serverless, priced per 1M pairs) |
| Q3 | `GLiNER2.5-multi-Decide` "if on Serverless" | **Not in the public catalogue** | Typed-decision and classify lists show only `fastino/GLiNER2.5-Decide`, `MoritzLaurer/deberta-v3-large-zeroshot-v2.0`, `knowledgator/gliclass-instruct-large-v1.0`, `vllm-sr/d3-ultra` as priced | Don't plan on a multilingual Decide variant; test Hinglish on the English one, or translate first |
| Q4 | `google/gemma-4-31B-it` is unavailable on Serverless (from the cookbook) | **Conflicting** | The catalogue now shows Serverless prices ($0.45 in / $1.50 out per 1M tokens) | Re-test before use; trust neither source alone |
| Q5 | Hisaab originality 9/10 and judge-simulation answer "Isn't this turn_messages_into_actions with Hindi?" | Too generous | J1's question was the right one, but the bigger threat was outside the cookbook (Tagaada) | Re-scored in ideation/02 |
| Q6 | CI Failure Detective: "They detect flakiness statistically or suggest fixes; we classify… and verify by re-run" | **Weakened** | BuildPulse now advertises "find them, quarantine them, then fix them" (https://buildpulse.io). Trunk "detects, quarantines, and eliminates" (https://trunk.io/flaky-tests). Nx Self-Healing CI proposes validated fixes (https://nx.dev/blog/nx-self-healing-ci). CircleCI Chunk reads build history (https://circleci.com/blog/fix-bugs-faster-with-circlecis-chunk-ai-agent). GitHub one-click CI auto-fix is reported via a secondary source (https://agentpatterns.ai/workflows/one-click-ci-auto-fix/) | Differentiation is now mostly "cheap SIE triage tier". That is an architecture claim, not a product claim (competitors/02) |
| Q7 | "Standard WhatsApp Export chat, no API needed" as the only ingestion | Incomplete | WhatsApp Business App **coexistence** can share chat history at onboarding (Kapso connect flow, step 9: "Share all chats", irreversible choice). Limits are thin and conflicting in secondary sources | kapso/03 |
| Q8 | "Registered: 202" | Stale | Luma shows "304 Going" at access today | Field is ~50% larger than assumed |
| Q9 | Record/replay cache as a demo safety net | Fine for the hackathon, but **disallowed in a cookbook contribution** | Cookbook AGENTS.md: "Recipes run live only: no recorded responses, replay mode, eval sets or scorecards in this repository" | Keep the hackathon product and any cookbook-shaped extraction separate (ecosystem/01) |

## 3. Missing research (iteration 1 never did it)
1. Competitor teardown of India-specific receivables products beyond Khatabook / Credgenics (Tagaada / OrderDak was missed; AI Accountant's reconciliation also missed).
2. Kapso / WhatsApp Business Platform constraints: templates, 24-hour window, sandbox limits, coexistence history.
3. A capability ablation: what each SIE model adds over a baseline. Iteration 1 listed 6–8 models per idea without justifying each one.
4. Exactly which models are on Serverless versus self-host only (Q2, Q3).
5. SIE Relay, the batch/jobs APIs, `remote="forbid"`, and per-request `served_by` metadata.
6. Cookbook contribution rules (AGENTS.md / CONTRIBUTING.md) and the new `why_sie/` folder (6 recipes measuring SIE serving behaviour, committed Nov 16–17).
7. User validation: still zero interviews.

## 4. New competitive threats
| Threat | Affects | Source |
|---|---|---|
| Tagaada / OrderDak Collections (Surge Software): reminders in English/Hindi/Hinglish, reply reading, promises, TDS matching, MSMED interest, Samadhaan packs; free plan or ₹1,199/month Pro | Hisaab (original) | https://www.surgesoftware.co.in/products/tagaada |
| OrderDak order entry: WhatsApp / PDF / photo orders → Tally sales orders with credit-limit holds and duplicate-PO checks | T1-04 Bolke Order, T1-13 Rate memory | https://orderdak.com |
| AI Accountant: AI vendor-bill matching for Tally, "reconciliation" marketing | New N1 Milaan (partial) | https://www.aiaccountant.com/products/vendor-bill-matching |
| Nx Self-Healing CI, CircleCI Chunk, FlyCI Wingman, GitHub one-click CI auto-fix (secondary source) | CI Failure Detective | see Q6 |
| BuildPulse / Trunk now claim to *fix* or *eliminate* flaky tests (advertised; not independently verified) | Any flaky-test idea | https://buildpulse.io, https://trunk.io/flaky-tests |

## 5. Unverified technical assumptions (still open)
| # | Assumption | How to verify |
|---|---|---|
| U1 | Whisper-large-v3-turbo on SIE handles Hinglish voice notes, especially numbers ("dhai hazaar", "saade teen") | superlinked/02, experiment X1 |
| U2 | GLiNER2.5-Decide gives usable probabilities on romanized Hindi | X3 |
| U3 | Cold-start behaviour: whether extraction/generation requests get relayed (SIE Relay) to "vetted inference partners" | Docs say embedding/rerank are never relayed; extraction and generation may be, unless `remote="forbid"`. **Privacy implication** for PII-bearing text. Verify with `served_by` metadata in X0 |
| U4 | $20 free Serverless credits are enough for development plus the demo | superlinked.com/models footer: "$20 Free credits … apply for $500 more" and an "inference grant" form. Measure spend per run |
| U5 | GLiNER2 schema extraction normalizes Indian amount formats ("1,25,000", "1.25 L") | X4 |
| U6 | OCR on Devanagari / handwritten challans | X5 |

## 6. Opportunities worth another look
1. **Two-party reconciliation** (the counterparty's ledger versus ours): Tagaada collects balance confirmations for CA firms but does not advertise explaining *differences*. Became N1 Milaan.
2. **Trade-scheme claims** for distributors: documented disputes (e.g., Honasa vs AICPDF on pending scheme claims, https://cwv.yourstory.com/2024/11/honasa-clarifies-quantum-unsold-inventory-distributors-body). Became N2.
3. **SIE-native engineering agents**: privacy remediation (pii-redact is a first-class SIE model) and retrieval model migration (SIE's catalogue of swappable models). Became E6 and E9.
4. **Ecosystem**: the cookbook asks contributors to "report the difference" when model output drifts from a README. That is a job an agent could do. Became E10.
