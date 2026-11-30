# Kapso Integration Architecture

Principle: Kapso is a **transport and human-handoff layer**, not the product. Use it only where a live message loop makes the agent's job real.

## Where Kapso genuinely helps
| Candidate | Kapso role | Value | Verdict |
|---|---|---|---|
| **N1 Milaan** (two-party reconciliation) | Send the balance-confirmation request to the counterparty's accountant; **receive their ledger statement back as a PDF/photo** (`message.received` with media); send the discrepancy schedule; record their "confirmed / not confirmed" reply | The agent gets new evidence in the middle of a task and re-plans, which is a real two-party loop on the channel Indian SMEs use | **Best use of Kapso** |
| H1 Sauda | Forward-looking capture of new chats after onboarding (coexistence echoes `business_app` messages) | Ongoing ingestion. Historical reconstruction still needs a chat export | Useful, but not for history |
| H0 Hisaab | Sending reminders | Tagaada already does this (competitors/01) | Don't centre on it |
| Track 2 (E6, E2, E9, E10) | Incident or PR notifications to on-call over WhatsApp | Engineers use Slack/GitHub; WhatsApp adds a dependency, and judges won't credit it | **Do not use** |

## N1 + Kapso flow
```mermaid
sequenceDiagram
  participant O as Owner (our UI)
  participant A as Milaan agent
  participant K as Kapso (WhatsApp)
  participant C as Counterparty accountant
  O->>A: Reconcile with Sharma Traders FY26
  A->>A: Match our ledger vs last statement; 4 unexplained rows
  A->>O: Draft request "please share ledger 1 Apr–31 Oct" (approve?)
  O->>A: Approve
  A->>K: send text (inside 24h window) or template (production)
  K->>C: WhatsApp message
  C->>K: PDF ledger / photo
  K->>A: webhook message.received (+ media id) [HMAC verified, idempotency key stored]
  A->>K: GET media URL (≤5 min) → download → store
  A->>A: OCR + parse → re-match → hypotheses → evidence → converge
  A->>O: Reconciliation statement + adjustment schedule (approve?)
  O->>A: Approve
  A->>K: send document + summary
  C->>K: "Confirmed" / "CN-118 not received"
  K->>A: webhook → Decide: confirmed / disputes item → update state
```

## Implementation notes (from docs)
- **Webhook endpoint:** verify `X-Webhook-Signature` (HMAC-SHA256 over the raw body) before parsing. Dedupe on `X-Idempotency-Key`. Return 200 quickly and process asynchronously, because Kapso retries only twice (+10 s, +40 s).
- **Media:** fetch the download URL right away (Meta URL expires in 5 minutes) and persist the bytes. Treat every file as untrusted input.
- **Sending:** TypeScript `@kapso/whatsapp-cloud-api` or plain REST. Outside the 24-hour window you need an approved template, which the **sandbox cannot send**. For the demo, the counterparty (a teammate's phone) messages first, which opens the window.
- **Human approval:** keep approval in our UI. Kapso Inbox handoff is an option for the counterparty-facing conversation if a human wants to take over.
- **MCP:** `https://api.kapso.ai/mcp` lets Claude operate the number directly. Prefer our own narrow tools (send only approved drafts) over full-access MCP keys. Browser-scoped MCP is read-only by default.
- **Privacy:** Kapso stores messages indefinitely on Free. Set retention on a paid plan for real data. Use only synthetic or team data in the hackathon.
- **Transcripts:** Kapso auto-transcribes audio. We should still run SIE Whisper so SIE does the meaningful work, and we can compare the two.

## Dependency budget
Kapso adds: a webhook server reachable from the internet (tunnel for the demo), a free account, one sandbox session per test phone. The fallback when Kapso fails during the live demo is a "simulated inbox" that replays the same webhook JSON (clearly labelled as simulated).
