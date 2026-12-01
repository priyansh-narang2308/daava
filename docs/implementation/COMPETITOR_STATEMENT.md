# What Already Exists: Competitor Positioning Statement

## Closest Existing Product

**VipraTech: Claim Recovery for Distributors** ([https://vipratech.in/use-cases/distributor-claim-recovery/](https://vipratech.in/use-cases/distributor-claim-recovery/), accessed 2026-12-01; source `S14` in [12_SOURCE_REGISTER.md](../../research/pre_december_5/12_SOURCE_REGISTER.md)).

Based on its published product page and FAQ, VipraTech's Claim Recovery product is built explicitly for distributors and stockists rather than FMCG brands. It states that it:
- Tracks every claim raised on each principal.
- Ties raised claims to credit notes received and the principal's ledger to chase what is still owed.
- Reads Tally exports, claim sheets, and credit notes, and prepares claim sheets and supporting proofs in the principal's format for the distributor's team to submit.

## Other Adjacent Market Products

| Product | Primary Buyer | Documented Capability | Source |
|---|---|---|---|
| **VipraTech Distributor Scheme Claims Settlement** | FMCG Brands (trade marketing) | Enters circulars into a rule register and validates submitted distributor claim sheets and display photos | [S15](https://vipratech.in/use-cases/distributor-scheme-claims/) |
| **Bizom Trade Promotion Management** | FMCG Brands | Scheme design, smart assignment, budget control, and field execution for retail trade promotions | [S16](https://bizom.com/trade-promotion-management/) |
| **BeatRoute DMS** | Consumer Brands | Connects brands to distributors for orders, billing, stock, schemes, and claims | [S17](https://beatroute.io/platform/distributor-management-system/) |
| **FieldAssist FAi DMS Agent** | Consumer Brands / Enterprises | AI assistant layered inside a brand-deployed Distributor Management System | [S18](https://www.fieldassist.com/agentic-ai-in-dms) |

Note: Wipro Promax is a known brand-side Trade Promotion Management suite; its URL was not included in the live citations above because direct automated inspection returned HTTP 406 on 2026-12-01.

## What Daava Handles That Existing Products Do Not Show Documented Support For

VipraTech's Claim Recovery product already targets distributor-side tracking of raised claims, Tally exports, and credit-note reconciliation, so we do not claim "zero direct competition" or "first distributor-side claim tool."

Based on what VipraTech, Bizom, BeatRoute, and FieldAssist publicly document (`S14`–`S18`), Daava differs on four concrete workflows demonstrated in this repository:

1. **Unstructured multimodal field intake (Hinglish WhatsApp text + voice notes + delivery challans):** Salesmen and retailers send informal WhatsApp text, Devanagari/Hinglish voice notes (`openai/whisper-large-v3-turbo`), and invoice/challan inputs rather than clean Tally spreadsheets.
2. **Cross-script SKU matching that abstains instead of guessing:** Uses `BAAI/bge-m3` + `Qwen/Qwen3-Reranker-0.6B` with calibrated margins to match colloquial Hinglish/Devanagari names to canonical distributor SKUs and routes ambiguous or unmapped messages to `NEEDS_CLARIFICATION` rather than forcing a guess.
3. **Proactive pre-submission slab and duplicate discovery across unsent field evidence:** Computes deterministic slab payouts, holds partial/missing-bill cases (`ON_HOLD`), and blocks duplicate invoice/claim retries before a claim is raised on a principal.
4. **Fail-closed two-stage outbound guard with human approval gates:** Every drafted salesman WhatsApp reply must pass both a local safety classifier (`fastino/gliguard-LLMGuardrails-300M`) and deterministic amount/quantity/PII verification before queuing in the outbox, and senior claims route to explicit human approval (`APR-xxxx`) before any export or status transition.
