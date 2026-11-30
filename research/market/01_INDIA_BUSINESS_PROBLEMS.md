# Track 1 — India Business Problems (evidence-graded)

All sources accessed 2026-11-17; full list in `04_RESEARCH_SOURCES.md`. Grades: **A** = government/official or audited survey; **B** = reputable press reporting a named study; **C** = vendor/blog claim (directional only).

The organizer preview for Track 1 names: relationship-driven deals, credit terms, WhatsApp/phone follow-ups, multilingual documents, manual workflows. Problems below are filtered to fit that preview.

## P1. Delayed B2B payments and informal credit (strongest evidence)
- Delayed payments owed to MSMEs: **₹7.34 lakh crore** (GAME/FISME/C2FO *Delayed Payments Report 3.0*, Nov 2025) [B — c2fo.com newsroom; freepressjournal; smestreet]. Economic Survey 2025-26 coverage cites **₹8.1 lakh crore** stuck in dues [B — businesstoday.in, knnindia]. Figures differ by method; quote both with source.
- Legal remedies are slow: MSME Samadhaan accumulated ~2.57 lakh applications worth ~₹55,244 cr; replaced by an ODR portal from 15 Oct 2025 [B/C — kanakkupillai, sansalegal, livelaw; figures vary across sources → treat as approximate].
- **Section 43B(h)** (from 1 Apr 2024): a buyer can deduct payments to registered micro/small suppliers only if paid within 15 days (no agreement) or 45 days (written agreement) [A/B — india-briefing, taxscan Rajya Sabha note, outlookbusiness]. Reported side-effect: suppliers avoid enforcing for fear of losing customers; some buyers shift to non-registered suppliers [B — taxscan, yourstory].
- Day-to-day reality: credit terms and promises are negotiated on WhatsApp/phone, not in contracts; follow-ups are manual [C — distributor-reminder vendor blogs (landing-3si, vyapar); B — inc42 WhatsApp Business coverage: WhatsApp-commissioned survey says 77% of Indian SMEs feel it helps reach customers].
- **Gap**: tools exist for *sending reminders* (Vyapar, Khatabook, OkCredit, Tally add-ons) and for *lenders' collections* (Credgenics with WhatsApp bot + Swaara voicebot). We found **no** tool that reconstructs *what was actually agreed* (price, credit days, partial deliveries, disputes, promises) from the messy conversation history and reconciles it against the ledger before following up. That is the AI-shaped part.

## P2. GST input-tax-credit mismatches (GSTR-2B vs purchase books)
- Buyers lose ITC when suppliers file late/wrong; resolution = chasing suppliers individually [B/C — Tally Solutions guides, ginesys, kanakkupillai, patronaccounting].
- Fit: strong pain, document-heavy, supplier follow-ups on WhatsApp. Weakness: reconciliation itself is deterministic matching (many tools do it: Tally, ClearTax); AI value is mainly in the chasing + reading invoices.

## P3. Freight POD / shortage / damage disputes
- Shippers, transporters, consignees dispute shortages via photos, LR copies and calls; claims settle slowly [C — Fretron ePOD, peakflo, sagarinfotech].
- Fit: multimodal, multi-party. Weakness: cookbook overlap (check_delivery_against_po); evidence mostly vendor marketing.

## P4. Distributor/kirana order capture from voice & chat
- Orders arrive as WhatsApp voice notes/text in Hinglish with slang SKU names; manually keyed into billing [C — vendor blogs; B — yourstory WhatsApp commerce].
- Fit: good SIE use (ASR+NER+catalog matching). Weakness: crowded (many "WhatsApp ordering" startups); overlap with match_products_to_catalog + turn_messages_into_actions.

## P5. Working-capital lending from alternative data
- MSME credit gap cited at ~₹81 lakh crore in some reports [C — whalesbook; treat cautiously]. Cash-flow-based lending recommended by Economic Survey coverage [B — theweek].
- Fit: needs real data and regulation (RBI); risky to demo credibly.

## Ranking of problems for Track 1
| Problem | Evidence | AI-shaped (needs perception + judgement) | SIE fit | Demo-ability | Originality | Verdict |
|---|---|---|---|---|---|---|
| P1 B2B commitments & receivables | A/B | High (multilingual, multimodal, contradictory) | High | High (synthetic chats) | High | **Primary** |
| P2 GST ITC chasing | B/C | Medium | Medium | High | Medium | Secondary module of P1 |
| P3 Freight disputes | C | High | High | Medium | Medium | Alternative |
| P4 Voice orders | B/C | High | High | High | Low–Med | Alternative |
| P5 Alt-data credit | B/C | Medium | Low–Med | Low | Medium | Reject |

**Caveats**: no primary user interviews yet → assumption A1 in decision/01. Recommend 5 calls with distributors/traders before Dec 5 (see decision/04).
