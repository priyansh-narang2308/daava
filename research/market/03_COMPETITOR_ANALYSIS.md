# Competitor Analysis

Accessed 2026-11-17. Claims about competitors come from their own sites/press; not independently verified.

## Track 1 — B2B receivables / relationship tools in India
| Product | What it does | Language/voice | Reconstructs agreed terms from chats? | Gap we exploit |
|---|---|---|---|---|
| Khatabook / OkCredit | Digital udhaar ledger, SMS/WhatsApp reminders | UI in Indian languages | No — ledger entries are manual | We read the conversation instead of asking for manual entry |
| Vyapar / Tally (+ reminder add-ons) | Billing, GST, payment reminders | Limited | No | We explain *why* a balance is contested and what was promised |
| Credgenics (ChatR, Swaara voicebot) | Lender-side collections, voice/WhatsApp bots, 8+ languages | Yes | No — collections on loans, not B2B trade terms | Supplier-side, relationship-preserving, evidence-based |
| Voice AI (Bolna, Skit, Gnani; ~₹2–5/call reported) | Outbound voice agents | Yes | No | We decide *what* to say and *whether* to call |
| WhatsApp Business API BSPs (Interakt, Wati, AiSensy) | Templated broadcasts, chatbots | Yes | No | Templates need approval; we draft, human sends |
| TReDS (RXIL, M1xchange, Invoicemart) | Invoice discounting | — | No | Our ledger could feed TReDS-ready invoice lists (future) |
| Sarvam (Saaras V3 STT) | Indic/Hinglish ASR | Strong (vendor claims) | — | Not SIE; potential benchmark comparator only |

## Track 2 — CI/flaky-test tooling
| Product | What | Gap |
|---|---|---|
| Trunk Flaky Tests, BuildPulse, Datadog CI | Detect & quarantine flaky tests by statistics | Statistical, needs history; don't explain or fix |
| GitHub Copilot / Autofix | Fix suggestions, security autofix GA Oct 2026 | Not a failure *classifier* with verified re-run |
| Cursor/Claude Code/Codex | General coding agents | Expensive per failure; no cheap triage tier |
| Cookbook route_coding_tasks | Cascade cheap→frontier | Coding tasks, not failure triage |

## Hackathon competitors (likely)
Other teams will gravitate to: RAG chatbots over docs, SRE runbook agents, WhatsApp ordering bots, invoice OCR. Our concepts avoid the most obvious ones.
