# Experiments and Open Questions (before Dec 5)

## Experiments (need your go-ahead to spend SIE credits)
| ID | What | Who / time | Cost risk | Unblocks |
|---|---|---|---|---|
| X0–X10 | SIE validation suite (`superlinked/02`, runner in `superlinked/experiments/`) | 1 person, ~1 day incl. data creation | Within $20 free credit (estimate from catalogue prices; verify on console after X0) | Every candidate |
| K1 | Kapso sandbox round-trip with an image from a second phone | 1 hour | Free plan; sandbox service messages use project credits | N1 |
| D1 | Build the N1 synthetic data generator spec (not code): 6 difference types, 3 statement formats | 2 hours | none | N1 |
| D2 | Pick the OSS app for E6's "real run" (small, permissive license, has logging) | 1 hour | none | E6 |

## User validation (no credits, high value)
| ID | Who | Questions | Kill/keep signal |
|---|---|---|---|
| V1 | 3–5 accountants / CAs / family-business owners | How often do party ledgers disagree at year-end? How long does one take to resolve? Which causes are most common? Would you send a statement over WhatsApp? | Keep N1 if ≥3 say it is a recurring multi-hour task |
| V2 | 2 backend/security engineers (fintech/healthtech) | Have you found PII in logs? How did you fix it? Would a PR-producing tool be used? | Keep E6 if ≥1 has a concrete recent incident |
| V3 | 1–2 FMCG distributors | Scheme-claim pain, formats, deductions | Promote N2 if strong |

## Desk research still missing
1. Meta's **official** coexistence history-sync limits (window, media, groups). Secondary sources conflict.
2. DPDP Act 2023 / DPDP Rules: dates and obligations relevant to logging, from a primary government source.
3. Whether AI Accountant or Tally already reconciles counterparty statements (product docs or a trial).
4. Semgrep / Datadog Sensitive Data Scanner / Nightfall docs, to confirm or kill E6's "fix at source + proof" gap.
5. Trunk / BuildPulse docs on what "fix" means.
6. Remaining SIE docs: Custom Evals, Quality Evaluation (before building any harness).

## Questions for organizers
See `02_HACKATHON_REQUIREMENTS_REGISTER.md` §E (7 questions). Most important: frontier LLMs in Track 1, SIE credits, submission format.

## Open technical questions
- Does Whisper on SIE accept a language hint? (Not documented in the pages read.)
- Do Decide's probabilities stay calibrated after Hindi→English translation by Hy-MT2?
- Is `google/gemma-4-31B-it` really usable on Serverless now (catalogue says yes; cookbook said no)?
- Does `remote="forbid"` make first calls wait out the full cold start (minutes)? Measure in X0.
