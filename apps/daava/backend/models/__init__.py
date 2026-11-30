"""Daava domain models (Pydantic v2).

- money.py    Money, Quantity, round_paise, fmt_inr            (DAAVA-009)
- evidence.py EvidenceRef, Provenance (incl. SIE model + served_by)  (DAAVA-010/012)
- scheme.py   Scheme, Slab                                     (DAAVA-010)
- erp.py      Sku, Party, InvoiceLine, LedgerEntry             (DAAVA-011)
- claim.py    Claim, ClaimLine, ClaimStatus state machine      (DAAVA-012)
- message.py  InboundMessage (from Kapso webhooks), OutboundMessage, GuardVerdict (DAAVA-013)
"""
