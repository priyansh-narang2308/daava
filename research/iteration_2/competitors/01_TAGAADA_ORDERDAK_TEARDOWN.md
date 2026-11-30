# Tagaada / OrderDak Teardown

Sources (fetched 2026-11-17; pages show "Last updated 1 November 2026"):
- Product page: https://www.surgesoftware.co.in/products/tagaada
- Collections site: https://tagaada.com (renders as "OrderDak Collections")
- Order entry: https://orderdak.com
- Company: https://www.surgesoftware.co.in/ ("50+ AI products")

**Method limits:** I read the marketing pages only. I did **not** sign up, use the app, watch the demo videos or see real screenshots. "Observed" therefore means "stated on their own page". Nothing here was independently verified. The pages are unusually specific and candid (they list what is *not* available), which raises my confidence in the stated limits.

## What they state the product does
| Capability | Stated? | Detail / status as stated |
|---|---|---|
| Import outstanding invoices | Yes | Tally Bills Receivable report, Zoho Books receivables, Excel/CSV/Google Sheets; OrderDak bridge on the Tally PC syncs every 15 min. Tally/Zoho integrations "In pilot" on the product page |
| Plan who to chase | Yes | Planner with quiet hours, holidays, contact caps; risk score from amount, age, payment history, promises kept ("explainable") |
| Reminders | Yes | Email and WhatsApp; "Reminder templates in 3 languages across 5 stages and 8 industries". **Tagaada site: "Reminder templates are ready in English. Hindi and Hinglish templates are drafts for you to read before use."** |
| WhatsApp sending | Partial | "WhatsApp Cloud API: In pilot". Without a Business Platform number, the user sends each reminder from their own phone "in one tap" |
| Reading replies | Yes | "AI turns replies into a promise date, a dispute or a payment claim." **"Disputes, and replies that are not in English, always go to a person."** "Amounts and UTR numbers must appear in the customer's message before they are recorded" |
| Promise tracking | Yes | "Will pay Friday" becomes a dated promise followed up if missed |
| Payment links | Yes (pilot) | Razorpay link or UPI QR |
| Bank reconciliation | Yes | Bank statement credits matched to customer and bill, TDS-aware; a person confirms each match |
| MSMED | Yes | 45-day due dates, days late, Section 16 interest; Samadhaan pack download |
| Analytics | Yes | DSO calculator, statements of account, "Ask your books" Q&A |
| CA view | Yes | Many businesses, document collection, **year-end balance confirmations** |
| Autonomy | Yes | Suggest / Approve / Auto modes |
| Model | Yes | "Open-source Qwen model on Surge's in-house AI server, with no external fallback. Every AI step has a manual alternative." Deterministic interest, DSO, risk and planner |
| Not available | Stated | Voice-call reminders. OrderDak: "Not available yet: a direct WhatsApp Business connection, handwritten slips, voice notes, and posting straight into Zoho, Busy or Marg." |
| Pricing | Stated | Part of OrderDak: 14-day trial, then free plan or Pro ₹1,199/month + GST |

OrderDak (sibling product) states: one inbox for orders from email, pasted WhatsApp text, PDF, Excel and printed-order photos; line matching to Tally stock items that learns per customer; checks for party rates, credit limit, stock, pack size, duplicate PO, GSTIN check digit and GST type; Tally Sales Order XML or bridge (beta).

## Answers to the brief's eight questions
1. **What does Tagaada already solve?** By its own statements, the *collections workflow*: import → prioritize → remind → parse English replies → track promises → match bank credits (TDS-aware) → MSMED/Samadhaan. This is the core of iteration-1 Hisaab's "follow-up" half.
2. **What is merely advertised or partial?** WhatsApp Cloud API, Tally/Zoho sync and payment links are "In pilot". Hindi/Hinglish templates are "drafts". Non-English reply understanding is routed to a person. There are no voice notes and no handwritten slips.
3. **Which parts of Hisaab overlap?** Reminders, promise tracking, reply classification (promise/dispute/payment claim), MSMED/43B(h) clocks, and DSO overlap **directly**. Iteration-1 Hisaab's "ranked follow-up list with drafts" is essentially Tagaada's planner.
4. **What is not adequately solved (per their own statements)?** (a) Understanding Hindi/Hinglish *inbound* text and **voice notes**. (b) Handwritten challans and slips. (c) **Explaining why** a balance differs: reconstructing what was agreed (rates, discounts, short supply, returns) from past conversations. (d) Reconciling **our ledger against the counterparty's ledger**. They collect balance confirmations, but nothing says they explain differences.
5. **Is trade-agreement reconstruction a category or a feature?** Most likely a **feature** of a collections or reconciliation product. Surge could add it, since they already run a Qwen model, parse replies and have a CA view. Two-party ledger reconciliation (N1) is closer to a distinct *job* with its own buyer (accounts teams and CA firms at year-end), but it could also end up as a feature of accounting tools (see AI Accountant in 03).
6. **Would a customer choose our product instead?** For collections reminders, no: Tagaada is free or cheap and further along. A customer might choose a tool that **closes a disputed balance** (explains the difference with evidence and gets a confirmation) when the dispute is the reason they aren't being paid. That is a hypothesis, untested.
7. **What evidence would prove it?** (a) 5+ owners or accountants saying that unexplained differences or disputes, rather than forgetting to remind, block collection. (b) A count, from one real business, of how many open balances are disputed versus simply unpaid. (c) A CA firm confirming that year-end balance confirmation mismatches take hours per party. None of this exists yet.
8. **Is Hisaab still competitive enough to pursue?** **Original Hisaab: no.** Its follow-up half is Tagaada's product. The parts that survive are the hard perception and reasoning parts (Hinglish, voice, handwriting, contradiction resolution), and those become N1 Milaan (ledger-first, lower language risk) and H1 Sauda (conversation-first, higher language risk).

## Positioning if we stay in this space
"Tagaada chases; Milaan settles." This is complementary, not competitive: Milaan's output (an agreed, evidence-backed balance) is exactly what a collections tool needs as input. Say this openly to judges, since naming the competitor builds credibility.
