# Judge Red Team: trying to kill every leading concept

The 12 questions from the brief, applied to each top candidate. Verdict: **Survives / Wounded / Killed**.

## N1 Milaan
| Question | Honest answer |
|---|---|
| Already exists? | Partly. Balance-confirmation collection exists (Tagaada CA view); reconciliation is marketed by AI Accountant. Explaining differences with conversational evidence: not found. **Unverified absence.** |
| Painful? | Plausible, **unvalidated**. No interviews yet. |
| Differentiated? | Yes, if the demo shows evidence-backed explanations rather than row matching. |
| Does SIE matter? | OCR + schema + Decide + retrieval do the perception. Without them it is a CSV diff. |
| Needs autonomy? | Matching is deterministic. Explaining residuals needs hypotheses and evidence-seeking, which is the agentic part. The **agent must not be in the matcher**. |
| Could a deterministic workflow do it better? | For exact matches, yes, and we use one. For residuals, no: causes vary and the evidence is unstructured. |
| Overcomplicated? | Risk if Kapso + voice + 5 models all ship. Cut voice first. |
| Live-demo failure? | OCR misreads the counterparty statement photo → show the confidence gate asking the owner to confirm two cells. That gate is a feature. |
| Verifiable? | Yes: the balances converge or the residual is shown. |
| Why judges might reject | "This is accounting software, not an agent." Counter: show the agent requesting a missing credit note via WhatsApp and re-planning when it arrives. |
| Memorable a year later? | "The agent that made two ledgers agree, with receipts." Moderate. |
| Superlinked reference app? | Plausible as a `finance/` recipe. |
| **Verdict** | **Survives** (wounded by unvalidated pain) |

## E6 PII Leak Plumber
| Question | Honest answer |
|---|---|
| Already exists? | Detection exists widely; source fixing + runtime proof is uncommon (**to verify**). |
| Painful? | Yes for regulated teams; urgency depends on DPDP enforcement (verify). |
| Differentiated? | Yes if the demo shows runtime capture → source fix → zero leaks on re-run. |
| Does SIE matter? | Central: pii-redact is the detector. Regex alone misses names and addresses in free text. |
| Needs autonomy? | Locating and choosing fixes across sinks needs judgement; masking everything blindly breaks things. |
| Deterministic better? | Regex + lint rules catch structured IDs; the ablation must show SIE's added recall. |
| Overcomplicated? | Low risk. |
| Live-demo failure? | Patch breaks a test → the agent sees the red test and revises. Rehearse it; it can be shown deliberately. |
| Verifiable? | Yes, the re-run. |
| Why judges might reject | "Seeded leaks are staged." Counter: also run on one real OSS app and report whatever it finds, including nothing. |
| Memorable? | "Watched the app bleed Aadhaar numbers into logs, then fixed it with one PR." High. |
| Superlinked reference app? | Strong showcase of `pii-redact`. |
| **Verdict** | **Survives** |

## E10 Recipe/README Drift Sentinel
| Question | Answer |
|---|---|
| Painful? | Mild for most teams. Real for the SIE cookbook (50+ live recipes). |
| Why reject | "Built for the sponsor, not for users." Could look like flattery. |
| Live risk | Finds zero drift. Then the demo is weak unless drift is seeded. |
| **Verdict** | **Wounded**. Better as an *ecosystem side-contribution* than as the main entry. |

## E9 Retrieval Model Migration
| Question | Answer |
|---|---|
| Needs autonomy? | Weakest here: largely a pipeline. Agentic depth comes from segment analysis and the decision. |
| Why reject | "An eval script with an LLM on top." |
| Memorable? | To Superlinked engineers, yes; to Geek Room judges, less so. |
| **Verdict** | **Wounded**. Strong only if official criteria weight SIE usage heavily. |

## E2 Flake Fixer
| Question | Answer |
|---|---|
| Already exists? | Vendors claim it. |
| Live risk | Stress runs take time; flakes may not reproduce on stage. Pre-record the 200× run but show a live 20× run. |
| SIE | Supporting only, so "SIE meaningful" is arguable. |
| **Verdict** | **Wounded** (originality + SIE fit) |

## H1 Sauda
- Killed if X1/X3 fail. If they pass, it is the most "India-real" demo, but it overlaps Tagaada's reply parsing for the English part. **Conditional survivor.**

## CI Failure Detective
- "GitHub already does this" is a one-line rejection. **Killed as a main entry**; keep its triage layer as a component idea.

## Original Hisaab
- "Tagaada does this, cheaper, and it's live." **Killed** in its original form.

## Cross-cutting rejection risks
1. **Synthetic data everywhere.** Mitigation: one real artefact per demo (a real OSS repo for E6; a real anonymized ledger from a family business for N1, with consent).
2. **Too many models.** Mitigation: show the ablation table; drop any model that doesn't pay.
3. **Cold starts on stage.** Mitigation: pre-warm, `remote="forbid"` only where PII is involved, record a backup video.
