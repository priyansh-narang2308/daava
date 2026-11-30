# Updated Provisional Ranking (not a final choice)

No project is selected. The official briefs and criteria arrive Dec 5; this ranking is an input to `02_DECEMBER_5_DECISION_FRAMEWORK.md`.

## Five strongest overall (effectively tied: 78.5 → 73.5)
| Rank | Candidate | Track | Score (our weights) | One-line case | Biggest doubt |
|---|---|---|---|---|---|
| 1 | **N1 Milaan**: two-party ledger reconciliation | 1 | 78.5 | Agent explains why two ledgers disagree, with evidence, until they converge | Pain unvalidated (0 interviews) |
| 2 | **E6 PII Leak Plumber** | 2 | 77.5 | Agent catches an app leaking Aadhaar/PAN/UPI into telemetry, fixes the source, proves zero leaks | Competitor gap unverified; detector recall on Indian IDs |
| 3= | E10 Recipe/README Drift Sentinel | 2 | 75.5 | Keeps example repos honest | Narrow problem; may find nothing |
| 3= | E9 Retrieval Model Migration | 2 | 75.5 | Agent decides and executes a safe embedding/reranker switch | Feels like an eval script |
| 5 | E2 Flake Fixer with proof | 2 | 73.5 | Statistical proof that a flake is fixed | Vendors claim similar; SIE is supporting |

Tied just below at 73.0: **H1 Sauda** (conditional on Hinglish tests), N2 Scheme claims, E1 Bisect Hunter.

## Answers to the brief's decision questions
| Question | Answer |
|---|---|
| Strongest Track 1 | **N1 Milaan.** H1 Sauda is the alternative if Hinglish tests pass and the official brief stresses conversations/voice |
| Strongest Track 2 | **E6 PII Leak Plumber** |
| Does Hisaab survive? | **Original form: no** (Tagaada/OrderDak overlap; 65.0). Its hard core survives as Milaan (ledger-first) or Sauda (conversation-first) |
| Is CI Failure Detective differentiated? | **No longer** (GitHub, CircleCI, Nx, BuildPulse, Trunk; 69.0) |
| Best use of Kapso | N1: receiving the counterparty's statement and confirmation over WhatsApp mid-task. Not in Track 2 |
| Strongest SIE architecture | E6 (pii-redact at the core + Decide + retrieval for code location) and N1 (OCR → gliner2 schema → Decide → bge-m3 + Qwen3-Reranker-4B → pii-redact), both behind a deterministic verifier. E9 uses the most SIE surface but has less agentic depth |
| Most memorable live demo | E6: "watch the app leak Aadhaar numbers into logs, then one PR makes it stop, proven by re-run". Runner-up: N1's live WhatsApp photo of a ledger turning into a ₹0 residual |
| Strongest ecosystem opportunity | E6 as a cookbook `security/` recipe + OSS tool; runner-up: a Hinglish evaluation set submitted as an SIE issue |
| Biggest remaining risks | (1) Official briefs may not fit any candidate. (2) Zero user validation for N1. (3) No SIE measurement at all yet (credits/authorization). (4) Competitor gaps for E6 unverified. (5) Hinglish quality unknown (blocks H1). (6) Frontier-LLM policy for Track 1 unknown |

## What changed since iteration 1
- Hisaab and CI Failure Detective both fell out of the top 5 because of competitors found this iteration.
- The new leaders are ideas where the **agent produces a verifiable artefact**: converged balances, zero-leak re-runs, a statistical proof.
- In Track 2, ideas that put an **SIE model at the core** (pii-redact, retrieval models) rank above ideas where SIE is supporting.
