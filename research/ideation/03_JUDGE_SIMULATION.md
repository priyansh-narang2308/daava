# Adversarial Judge Simulation

Simulated personas (our invention, not real judges): **J1 Superlinked engineer** (cares about SIE use, honest measurement), **J2 Geek Room / startup judge** (problem, demo, polish), **J3 Skeptical ML engineer** (looks for wrappers and fake demos), **J4 Indian SMB operator** (would I use it?).

## Hisaab (T1-01)
| Judge | Toughest question | Our best answer | Residual risk |
|---|---|---|---|
| J1 | "Isn't this our turn_messages_into_actions recipe with Hindi?" | That recipe turns one person's messages into actions. Hisaab keeps multi-party *commercial state over time* and reconciles it against a ledger. We credit the recipe's Decide-then-extract pattern openly. | Medium — need the reconciliation & follow-up loop visibly central |
| J1 | "Which SIE models, why, measured how?" | Table of 6–8 models with per-stage accuracy on our gold set, credits per message, misses listed | Low if eval done |
| J3 | "Your data is synthetic; does Whisper actually handle Hinglish?" | Show the real WER on team-recorded clips, plus the abstention flow when confidence is low | **High if numbers are poor** |
| J3 | "Couldn't Claude alone read the chat?" | Cost/PII/latency comparison table: Claude-only vs SIE+Claude on 300 messages; Claude never sees raw phone numbers/UPI IDs | Low |
| J2 | "Who pays?" | Distributors already pay for Tally/Vyapar; the pitch is ₹ recovered and days-sales-outstanding (DSO) reduced; route to market via accounting-software integrations | Medium (no interviews yet) |
| J4 | "My buyers will get angry if a bot messages them" | Nothing is sent without approval; tone adapts to the relationship; the agent suggests a call rather than a message for key accounts | Low |
| J4 | "My chats are in WhatsApp, not your app" | Standard WhatsApp "Export chat" (.txt + media), no API needed; the WhatsApp Business API is future work | Low |

## CI Failure Detective (T2-01)
| Judge | Toughest question | Best answer | Residual risk |
|---|---|---|---|
| J1 | "Single embeddings call?" | No: Decide classification, NER extraction, redaction, guard, embeddings and rerank, with per-stage metrics | Low |
| J3 | "Seeded failures are easy" | Include ambiguous cases plus a real OSS repo's historical failures (e.g. GitHub Actions logs of a public project), and report misses | Medium |
| J2 | "Trunk/BuildPulse/Copilot already do this" | They detect flakiness statistically or suggest fixes; we classify the first occurrence, explain with evidence, and verify by re-run at a fraction of LLM cost | **Medium-high** (crowded) |
| J4 (eng manager) | "Would I install it?" | GitHub Action, read-only by default, comments only | Low |

## Verdict of simulation
Both survive. Hisaab has the higher ceiling (originality, India-specific, preview fit) and one large technical risk (Hinglish quality). CI Detective has a higher floor and a strategic risk (crowded market, "seen it"). Choose Hisaab **conditional on the Day-0/Day-1 language test** (decision/03).
