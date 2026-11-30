# Kapso Documentation Audit

Source of navigation: https://docs.kapso.ai/llms.txt (349 linked pages, fetched 2026-11-17). I downloaded and read 45 pages relevant to our candidates as raw `.md`; the list is in the table. The remaining ~300 pages are mostly API-reference endpoints plus Brazil Pix, tech-provider onboarding, broadcasts, workflow node references and migration guides. I did not read those in full, and nothing below relies on them.

Status: **R** = read in full · **S** = skimmed / grepped · **I** = indexed only.

| Area | Page (URL under https://docs.kapso.ai) | St | Documented facts | Relevance |
|---|---|---|---|---|
| Overview | `/docs/introduction.md` | R | Kapso is "WhatsApp for developers": API key + connected number. Free plan includes a pre-verified number at no cost | All |
| Data model | `/docs/platform/whatsapp-data.md` | R | Stores conversations, messages, media, contacts, calls. **Audio transcripts are automatic** (provider, detected language, duration). Message history API `GET /{phone_number_id}/message_history` gives **delivery status only, not content**. Retention: indefinite by default; paid plans can set 30 d–12 mo | Ingestion, privacy |
| Pricing | `/docs/whatsapp/pricing-faq.md` | R | Free 2,000 msgs/month (inbound + outbound count), 1 number, 1 GB media; Pro 100k msgs, 3 numbers. Meta charges per delivered message; **since Oct 1, 2026 non-template messages are billable "service" messages beyond 1,000 free per number per month**. Sandbox number included in all plans | Cost |
| Sandbox | `/docs/how-to/whatsapp/use-sandbox-for-testing.md` | R | Shared sandbox number; activate by sending a 6-char code from **your own** phone (expires 15 min). Sandbox: text + interactive yes; **templates no; multiple recipients no; sync from WhatsApp no** | Demo feasibility |
| Rate limits | `/api/rate-limits.md` | R | Free 100 req/min (fixed window); 429 with `Retry-After`; workflow burst 5/s/workflow on Free. Meta limits apply on top | Ops |
| Connect a number | `/docs/how-to/whatsapp/connect-whatsapp.md` | R | Dedicated (Cloud API) or **coexistence** with the WhatsApp Business App. Coexistence step 9: "Share chat history — **Share all chats** or **Don't share chats** … You cannot change this decision later" | **History question** |
| Coexistence troubleshooting | `/docs/how-to/whatsapp/coexistence-troubleshooting.md` | R | "Less stable than a dedicated Cloud API connection"; known issues: occasional disconnects, first inbound messages may not reach Kapso immediately, **calling unavailable**; Meta restrictions still apply; error 3441045 = not eligible, no reason given | Risk |
| Instant setup | `/docs/platform/phone-numbers/instant-setup.md` | S | Kapso-managed pre-verified numbers for fast onboarding | Demo |
| Webhooks overview | `/docs/platform/webhooks/overview.md` | R | Events for messages, conversations, delivery. **Retries: immediately, +10 s, +40 s (3 attempts, ~50 s)**; return non-200 to retry. Optional batching (1–100 msgs, default 50) with ordering timeout of 30 s | Reliability |
| Webhook security | `/docs/platform/webhooks/security.md` | R | HMAC-SHA256 of the raw body in `X-Webhook-Signature`; timing-safe compare; verify against the raw bytes | Security |
| Webhook advanced | `/docs/platform/webhooks/advanced.md` | R | `X-Idempotency-Key` header for dedupe; `X-Webhook-Event`; `X-Webhook-Batch` | Idempotency |
| Message events | `/docs/platform/webhooks/message-events.md` | R | `message.received`, `message.status_updated`. Message origin values include **`business_app`** (echoed from the WhatsApp Business App) and **`history_sync`** ("Backfilled during message history import, only if project ran sync"). `message.kapso` adds `content`, `transcript` (audio), media helpers | **History & echo** |
| Project webhooks | `/docs/platform/webhooks/project-webhooks.md` + API refs | S | Project-level events (connection, workflow) | Ops |
| Legacy webhooks | `/docs/platform/webhooks/legacy.md` | S | Deprecated v1 format | — |
| Media | `/api/meta/whatsapp/media/get-media-url.md`, `download-media-file.md`, `upload-media.md`, `delete-media.md`; `/docs/whatsapp/typescript-sdk/media.md` | R | Get URL then download; **Meta URL valid 5 minutes**; a Kapso-hosted authenticated URL is also offered. Upload for sending | Docs/images/audio ingestion |
| Conversations | `/api/meta/whatsapp/conversations/list-conversations.md`; SDK `conversations.md` | S | List/get/update conversations; status active/ended | Context |
| TypeScript SDK | `/docs/whatsapp/typescript-sdk/introduction.md` | R | `npm install @kapso/whatsapp-cloud-api`; `WhatsAppClient` calls the WhatsApp Cloud API through Kapso | Build |
| CLI | `/docs/whatsapp/cli.md` | R | `npm install -g @kapso/cli`; manage messages, routing, webhooks; `kapso login` (OAuth); `kapso pull` for workflows/functions | Dev |
| MCP | `/docs/whatsapp/mcp.md` | R | Endpoint `https://api.kapso.ai/mcp`. Auth by browser sign-in (scoped, **read-only by default**) or project API key (full access) via `Authorization: Bearer` or `X-API-Key`. Tools: send messages, read conversations, manage templates, configure webhooks | Agent operating WhatsApp |
| Personal agent | `/docs/whatsapp/personal-agent.md` | R | Give an agent a number via OpenClaw, Hermes, Chat SDK, MCP or your own webhook; `@kapso/chat-adapter` for Chat SDK | Pattern |
| Inbox | `/docs/platform/inbox/overview.md`, `messaging.md`, `calls.md`, `automation.md`, `embedded.md` | R/S | Shared inbox. While a workflow runs, manual input is disabled until **Handoff** (button, HandoffNode or HandoffTool); **Resume from handoff** continues the workflow. Embeddable inbox | Human-in-the-loop |
| Workflows | `/docs/workflows/introduction.md`, handoff node, webhook node | S | Visual flows with Agent, Decide, Function, Webhook, Handoff nodes | Not needed (we orchestrate ourselves) |
| Templates | `/docs/whatsapp/templates/media-header.md` (+ index) | S | Templates required for business-initiated messages; sandbox cannot send templates | Outreach constraint |
| Setup links | `/docs/platform/setup-links/detect-connection.md` | S | Onboard customers' own numbers | Multi-tenant (future) |

## Not documented / not found
- An API to pull **full message content history** for a number. The only history path found is coexistence onboarding sync (`history_sync` origin). Exact window and media coverage are not stated in the pages read.
- Group chats: not addressed in the pages read.
- Per-message content export for compliance: not found (dashboard views exist).
