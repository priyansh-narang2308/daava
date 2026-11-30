# 05: Kapso Readiness Reference

Kapso is **optional**. Use it only if an official brief rewards a real WhatsApp channel. The Luma page allows mock APIs and sample data. Never connect a production number or send real business messages.

## Verified by execution (local mock, 2026-11-19)
`experiments/kapso_mock/mock_webhook_test.py` → `results/kapso_mock_results.json`, **11/11 cases as expected**:

| Case | Expected | Observed |
|---|---|---|
| Valid HMAC-SHA256 (hex) of raw body in `X-Webhook-Signature` | 200 | 200 |
| Body tampered after signing | 401 | 401 |
| Wrong secret | 401 | 401 |
| Same `X-Idempotency-Key` twice | 2nd acknowledged as duplicate, not reprocessed | as expected |
| Audio message with `message.kapso.transcript.text` | text taken from transcript | as expected |
| Image with `message.kapso.media_data` | content_type captured | as expected |
| `origin: history_sync` | flagged as history | as expected |
| Batch envelope `{"batch":true,"data":[...]}` + `X-Webhook-Batch: true` | 2 messages processed | as expected |
| Receiver fails twice, then recovers | delivered on 3rd attempt | [500, 500, 200] |
| Receiver fails 3 times | event lost | [500, 500, 500] |
Scope: this checks **our receiver logic against the documented contract**. It does not prove that live Kapso sends identical bytes. Payloads are copied from docs.kapso.ai webhook pages, read 2026-11-17.

## Documented facts we rely on (D)
| Fact | Source page (docs.kapso.ai) |
|---|---|
| Event names: `whatsapp.message.received/sent/delivered/read/failed`, `conversation.created/ended/inactive`, … | `/docs/platform/webhooks/message-events` |
| Payload separates `message` (with `kapso` block: direction, origin, has_media, content, transcript, media_url, media_data) and `conversation`; `phone_number_id` top-level | same |
| **Audio messages carry an automatic transcript** (`kapso.transcript.text`) | same |
| Do not assume `phone_number`, `from`, `to`, `wa_id` are present | same |
| HMAC-SHA256 of raw body; timing-safe compare; verify before parsing | `/docs/platform/webhooks/security` |
| `X-Idempotency-Key`, `X-Webhook-Event`, `X-Webhook-Batch`; with buffering on, every delivery is a batch | `/docs/platform/webhooks/advanced` |
| Retries: immediately, +10 s, +40 s (about 50 s total) | `/docs/platform/webhooks/overview` |
| Media URL valid 5 minutes, so download immediately | media API pages |
| Sandbox: activate from your own phone with a 6-character code; no templates, no multiple recipients | `/docs/how-to/whatsapp/use-sandbox-for-testing` |
| Free plan: 2,000 messages/month, 100 requests/min | pricing FAQ, rate limits |
| History: only one-time opt-in coexistence sync (`history_sync`); window and media coverage not stated | coexistence pages |

## Integration pattern (if used)
1. Receive: verify signature over **raw bytes**, dedupe on idempotency key, persist, return 200 within a second, process on a queue.
2. Media: fetch `media_url` inside the handler (5-minute expiry), store bytes, treat as untrusted input.
3. Voice: use Kapso's transcript **and** SIE Whisper, and compare on the X1 set before trusting either for Hinglish amounts.
4. Reply: only inside the 24-hour customer-service window. Templates are needed outside it, and the sandbox can't send them.
5. Fallback: a simulated inbox that replays the same JSON payloads, so the demo never depends on Meta or Kapso uptime.

## Not yet done (optional, free plan)
- K1: sandbox round-trip from a team phone with an image, to confirm the real payload matches the mock. About 1 hour.
- Measure Kapso transcript quality on the X1 prompts (send a few self-recorded voice notes to the sandbox).
