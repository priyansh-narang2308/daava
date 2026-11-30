# Kapso: Limitations, Historical Data, Feasibility

## The historical-data question
**Short answer:** connecting a number to Kapso does **not** give us a business's past WhatsApp history in general. Within the docs read, one narrow path exists.

| Source of past messages | Available? | Evidence |
|---|---|---|
| Dedicated Cloud API number | **No history.** Messages only flow from connection onward via webhooks | Kapso data page: Cloud API `message_history` returns delivery status only, not content |
| **Coexistence** (same number keeps using WhatsApp Business App) | **Partial, one-time, opt-in.** At onboarding the owner chooses "Share all chats" or "Don't share chats", and the choice is irreversible. Backfilled messages arrive with origin `history_sync` | Kapso connect-whatsapp step 9; message-events origin values |
| How far back, which media, groups | **Not stated in Kapso pages read.** Secondary sources (not Meta) say: up to ~6 months of 1:1 chats; groups excluded; one vendor (Wati) says media only ~2 weeks; another says no history is synced. They conflict | 360dialog https://docs.360dialog.com/docs/hub/embedded-signup/whatsapp-coexistence ; Wati https://www.wati.io/en/blog/whatsapp-coexistence-solution/ ; Meta's official page not retrieved |
| Personal WhatsApp (non-Business app) | **No.** Coexistence is for the WhatsApp Business App | Kapso coexistence pages |
| Old attachments / voice notes | Uncertain even with coexistence (see media claim above) | — |
| Device "Export chat" (.txt + media zip) | **Yes, manual and per chat.** No API; formats differ between Android and iOS | iteration-1 decision/01; open question 14 |

**Implication:** any "reconstruct the past from WhatsApp" product (Sauda / Hisaab) needs **manual chat export** as its ingestion path for history. Kapso only covers the present and future. Milaan is less exposed: its core inputs are ledgers and statements, which the counterparty can send fresh over Kapso.

## Other limitations
| Limitation | Effect | Mitigation |
|---|---|---|
| Sandbox cannot send templates or to multiple recipients | Business-initiated outreach can't be demoed truthfully in sandbox | Counterparty messages first (opens 24 h window), or a paid pre-verified number + an approved utility template (approval time unknown, so don't rely on it for Dec 5–11) |
| 24-hour customer service window | Follow-ups after 24 h need templates | Design flows that respond within the window. Template path is "production future work" |
| Coexistence instability ("occasional disconnects", first inbound may be delayed) | Live-demo risk | Use a dedicated sandbox/instant number for the demo |
| Free plan: 2,000 msgs/month, 100 API req/min | Plenty for a demo | — |
| Meta service-message billing since Oct 1, 2026 (1,000 free per number per month) | Small cost risk on production numbers; sandbox uses project credits | Keep message counts low; check balance |
| Webhook retries only ~50 s total | Lost events if our server is down | Queue + idempotency; reconcile via conversation list on startup |
| Media URL valid 5 min | Must download immediately | Synchronous fetch in handler, then process |
| Indefinite retention by default | Privacy | Synthetic data only; retention window on paid plan |
| Meta account restrictions/bans | Number could be blocked mid-event | Have the simulated-inbox fallback ready |

## Feasibility verdict
- **N1 Milaan + Kapso:** feasible in 7 days. Kapso work is about 1 day (webhook, verification, media fetch, send). The demo shows a real phone sending a statement photo.
- **Sauda/Hisaab + Kapso for history:** not feasible beyond coexistence's one-time opt-in sync, whose limits are unclear. Use chat export.
- **Track 2 + Kapso:** feasible but not valuable. Skip it.
- **Do not** make WhatsApp the centre: in N1 the agent's value is the reconciliation reasoning, and Kapso is how the evidence arrives.
