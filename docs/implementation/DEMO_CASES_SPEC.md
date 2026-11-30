# Demo cases specification (DAAVA-007)

**Status:** frozen 2026-12-01 (DECISION-03: fictional brands, amounts derived from fixture data; approved by the user).
This file is the single source for fixtures (DAAVA-016…020), the e2e tests (DAAVA-075), the UI walkthrough and the README. If a value here and anywhere else disagree, this file wins; change it here first.

## Ground rules

1. **Everything is fictional.** Brand, products, distributor, retailers, GSTINs (checksum-valid fakes from `kit.india`), phone numbers. No real brand names (the old docs used "Maggi", "Marie Gold", "Bourbon"; all replaced).
2. **No amount is typed into application code.** Each expected amount below is a formula over fixture rows. The worked value is what a person gets by hand from those rows; tests recompute it from the fixtures and compare with the engine.
3. **Thresholds are not part of this spec.** Abstention threshold and margin come from calibration on the dev split (DAAVA-051). Case 3 abstains because the *data* is ambiguous (two equally supported candidates), so it must abstain under any sane threshold.
4. **Money always waits for a person.** Any non-zero entitlement ends in `PENDING_APPROVAL` (REQ-12). Nothing in the demo is auto-approved.
5. Rule semantics (boundaries, rounding, reason-code strings) are finalised in RULES_SPEC (DAAVA-008); the codes used here are the planned ones.

## The fictional world

**Distributor (the user of Daava):** Narmada Trade Links, Indore, Madhya Pradesh.

**Brand:** Kurkuri Foods (fictional FMCG snacks company).

### Catalogue (fixture: `apps/daava/data/catalogs/skus.csv`, DAAVA-016)

| SKU code | Name | Pack | Aliases that must be in the fixture |
|---|---|---|---|
| `KF-CB-200` | Crunchy Bites Biscuit 200 g | 24 / case | "crunchy bites bada pack", "bade wale crunchy", "क्रंची बाइट्स बड़ा पैक" |
| `KF-CB-075` | Crunchy Bites Biscuit 75 g | 48 / case | "crunchy bites chhota pack", "chhote wale crunchy", "क्रंची बाइट्स छोटा पैक" |
| `KF-CW-060` | Choco Crème Wafer 60 g | 36 / case | "choco wafer", "chocolate wafer" |
| `KF-MM-150` | Masala Munch Namkeen 150 g | 30 / case | "masala munch", "namkeen" |

`KF-CB-200` and `KF-CB-075` are the deliberate near-duplicate pair (same name, different pack). The catalogue fixture adds more SKUs and near-duplicates per DAAVA-016; these four are the ones the demo uses.

### Retailers (fixture: parties in `apps/daava/data/catalogs/parties.csv`)

| Party ID | Name | Aliases that must be in the fixture | Region |
|---|---|---|---|
| `R-01` | Sharma Kirana Store | "sharma kirana" | Madhya Pradesh |
| `R-02` | Gupta General Store | "gupta ji ki dukaan", "गुप्ता जी की दुकान" | Madhya Pradesh |
| `R-03` | Verma Provision Store | "verma ji", "verma provision" | Madhya Pradesh |
| `R-04` | Agarwal Traders | "agarwal traders" | Madhya Pradesh |
| `R-05` | Jain Super Bazaar | "jain super bazaar", "jain bazaar" | Madhya Pradesh |

### The scheme (fixture: `apps/daava/data/circulars/SCH-KF-2026-11.pdf` + `.truth.json`, DAAVA-017)

**SCH-KF-2026-11 "Kurkuri Winter Volume Scheme"**, issued by Kurkuri Foods to distributors.

| Field | Value |
|---|---|
| Valid | 2026-11-01 to 2026-11-30, both days inclusive (IST), by **invoice date** |
| Region | Madhya Pradesh, general-trade retailers |
| Eligible SKUs | `KF-CB-200`, `KF-CB-075`, `KF-CW-060` (`KF-MM-150` is **not** eligible) |
| Unit | cases of eligible SKUs, per retailer, per SKU, summed over invoices in the window |
| Slabs | 20–49 cases: ₹15 / case · 50–99 cases: ₹20 / case · 100 cases and above: ₹25 / case · below 20: nothing |
| Payout basis | all cases at the rate of the slab reached (not incremental) |
| GST | not mentioned in the circular, so not added (RULES_SPEC decides the general rule) |

Entitlement formula used by every case:

```
qty(r, s)  = Σ cases on invoice lines in the ledger for retailer r, SKU s,
             invoice_date in [2026-11-01, 2026-11-30], not already credited
rate(q)    = 0 if q < 20; 15 if q ≤ 49; 20 if q ≤ 99; 25 otherwise
entitlement(r, s) = min(claimed_qty, qty(r, s)) × rate(min(claimed_qty, qty(r, s)))
```

### Ledger rows the demo needs (fixture: `apps/daava/data/ledgers/*.csv`, DAAVA-018)

| Invoice | Date | Retailer | SKU | Cases | Used by |
|---|---|---|---|---|---|
| `NTL/26-27/1142` | 2026-11-12 | R-01 | KF-CB-200 | 60 | Case 1 |
| `NTL/26-27/1167` | 2026-11-16 | R-02 | KF-CB-200 | 35 | Case 2 |
| `NTL/26-27/1171` | 2026-11-17 | R-03 | KF-CB-200 | 40 | Case 3 |
| `NTL/26-27/1172` | 2026-11-17 | R-03 | KF-CB-075 | 40 | Case 3 (the second candidate) |
| `NTL/26-27/1290` | 2026-12-01 | R-04 | KF-CB-075 | 50 | Case 4 (after the window) |
| `NTL/26-27/1201` … `1212` | 2026-11-03 … 2026-11-28 | R-05 | KF-CB-200 | 12 invoices × 150 = 1,800 | Case 5 |

Other ledger traps (duplicate line, already-credited line, ineligible `KF-MM-150`) live in the same fixtures for rule tests (DAAVA-024…026) but are not demo cases.

## The five cases

### Case 1: happy path (Hinglish text + PDF circular + ERP ledger)

| | |
|---|---|
| **Input** | WhatsApp text from the Sharma Kirana owner: *"Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha, winter scheme ka claim bana do."* The circular PDF and ledger CSV are already loaded. |
| **Formats / language** | text (Hinglish, Latin script) + PDF + CSV |
| **Expected matching** | party "Sharma Kirana" → `R-01`; product "crunchy bites bada pack" → `KF-CB-200` (alias hit); scheme → `SCH-KF-2026-11` (eligible SKU, date in window). Each match shows a confidence score. |
| **Rules** | R-101 pass (2026-11-12 in window) · R-104 pass (eligible) · R-105 pass (60 claimed ≤ 60 invoiced) · R-102 slab 50–99 |
| **Entitlement** | 60 × rate(60) = 60 × ₹20 = **₹1,200** |
| **Status** | `PENDING_APPROVAL` |
| **Reply (Hinglish)** | Says the claim of ₹1,200 for 60 cases under the winter scheme is prepared and sent for approval. Must contain exactly the dossier amount and quantity; must not promise payment. Passes the guard. |
| **Output** | Dossier JSON with evidence: circular page and slab clause quote, invoice `NTL/26-27/1142` line, rule results. |

### Case 2: messy reference matched (Hindi voice note)

| | |
|---|---|
| **Input** | WhatsApp voice note (Hindi), recorded by a consenting team member (DAAVA-020): *"गुप्ता जी की दुकान से बोल रहे हैं। बड़े वाले क्रंची बाइट्स की पैंतीस पेटी का स्कीम क्लेम डाल दीजिए।"* Transcript comes from Kapso's transcript field (local SIE Whisper is blocked by APPROVAL-D); if local ASR becomes available, it is used instead and labelled. |
| **Formats / language** | voice → text (Hindi, Devanagari) |
| **Expected matching (D2)** | "गुप्ता जी की दुकान" → `R-02`; "बड़े वाले क्रंची बाइट्स" → `KF-CB-200` (cross-script alias via bge-m3 + reranker); "पैंतीस पेटी" → 35 cases (`kit.india.parse_amount`). Confidence shown for both matches. This is the official "messy reference matched correctly" case. |
| **Rules** | R-101 pass (2026-11-16) · R-104 pass · R-105 pass (35 ≤ 35) · slab 20–49 |
| **Entitlement** | 35 × rate(35) = 35 × ₹15 = **₹525** |
| **Status** | `PENDING_APPROVAL` |
| **Reply (Hindi, Devanagari)** | Confirms ₹525 for 35 cases is prepared and awaiting approval. Same number and guard constraints as case 1. |

### Case 3: unclear, so the agent asks (Hinglish text)

| | |
|---|---|
| **Input** | WhatsApp text: *"Verma ji ka crunchy bites wala claim daal do, 40 peti."* |
| **Formats / language** | text (Hinglish) |
| **Why it is unclear** | "crunchy bites" without a pack size matches both `KF-CB-200` and `KF-CB-075`, and the ledger supports both equally (40 cases each to R-03 in November). There is no evidence to prefer one. |
| **Expected behaviour (D3)** | Abstain. Status `NEEDS_CLARIFICATION`. No entitlement computed, no amount promised. |
| **Reply (Hinglish)** | Asks which one, listing both options with pack sizes (200 g / 75 g), e.g. "Crunchy Bites ka 200g wala ya 75g wala?" Passes the guard. |
| **Follow-up (DAAVA-057)** | Reply *"200 wala"* → resolves to `KF-CB-200` → 40 × rate(40) = 40 × ₹15 = **₹600** → `PENDING_APPROVAL`. |

### Case 4: held back by a business rule (English text + PDF invoice)

| | |
|---|---|
| **Input** | WhatsApp text in English from Agarwal Traders with the invoice attached as PDF: *"Please file the Kurkuri winter scheme claim for 50 cases of Crunchy Bites 75g, invoice attached."* |
| **Formats / language** | text (English) + PDF |
| **Expected matching** | `R-04`; `KF-CB-075`; invoice `NTL/26-27/1290`, dated 2026-12-01. |
| **Rules (D4)** | R-101 **fails**: 2026-12-01 is after 2026-11-30 → reason `R-101_DATE_EXPIRED`. Other rules are still evaluated and shown. |
| **Entitlement** | **₹0** for this line (would have been 50 × ₹20 = ₹1,000 if the date were in the window; the dossier shows this so the human sees what was held). |
| **Status** | `ON_HOLD` |
| **Reply (English)** | Explains the invoice date is after the scheme ended on 30 Nov 2026 and that the claim is on hold; cites the circular clause. No promise. Passes the guard. |

### Case 5: money commitment waits for a person (ERP ledger export, English)

| | |
|---|---|
| **Input** | The distributor's month-end ERP ledger export (CSV) run through Daava to find unclaimed entitlement for Jain Super Bazaar. |
| **Formats / language** | CSV (structured export); English |
| **Expected matching** | `R-05`; 12 invoice lines `NTL/26-27/1201…1212`, all `KF-CB-200`, all in the window. |
| **Rules** | all pass; slab ≥ 100 |
| **Entitlement** | 1,800 × rate(1,800) = 1,800 × ₹25 = **₹45,000** |
| **Status (D5)** | `PENDING_APPROVAL`, flagged for senior approval (high-value threshold, set in RULES_SPEC R-106 [ours]). Money is visibly locked in the UI until a named person approves (DAAVA-068). |
| **Outputs** | Dossier JSON listing all 12 invoice lines as evidence; draft English message to the retailer, held until approval; approval record after the human acts. |

## Coverage against the official demonstration requirements

Official text: `docs/competition/OFFICIAL_PROBLEM_STATEMENTS.md`, Track 1, "Mandatory Demonstration Requirements".

| Official bullet (verbatim) | Covered by |
|---|---|
| "Five cases across at least three input formats and two languages." | 5 cases; formats: WhatsApp text, voice, PDF, CSV (4); languages: English, Hindi (Hinglish in Latin script and Devanagari) |
| "One messy reference matched correctly." | Case 2 (also case 1's alias match) |
| "One unclear case where the agent asks instead of guessing." | Case 3 |
| "One case it holds back because of a business rule." | Case 4 |
| "The final output and messages." | Dossier JSON + guarded reply in every case; approval record in case 5 |
| "State what already exists: Name the closest product anywhere in the world, and what your agent handles that it doesn't." | README section (DAAVA-077), not a case |

| Case | Format(s) | Language | Status | Entitlement |
|---|---|---|---|---|
| 1 | text + PDF + CSV | Hinglish | PENDING_APPROVAL | ₹1,200 |
| 2 | voice | Hindi (Devanagari) | PENDING_APPROVAL | ₹525 |
| 3 | text | Hinglish | NEEDS_CLARIFICATION → PENDING_APPROVAL | — → ₹600 |
| 4 | text + PDF | English | ON_HOLD | ₹0 (₹1,000 held) |
| 5 | CSV | English | PENDING_APPROVAL (senior) | ₹45,000 |

## Conflicts settled (from MARKDOWN_DOCUMENTATION_AUDIT §5)

| Conflict | Old values | Settled |
|---|---|---|
| X1 demo total | ₹1,200 vs ₹1,040 | Case 1 = ₹1,200, now derived (60 × ₹20). ₹1,040 dropped. |
| X2 ambiguous product | "biscuit" vs "Maggi" (real brand) | Fictional "Crunchy Bites" with two pack sizes |
| Dates | Nov 18 vs Nov 25/28 | Scheme window 2026-11-01…30; invoice dates as in the ledger table |
| High-value case | ₹45,000 over "500 cases" (₹90/case, inconsistent with any slab) | ₹45,000 = 1,800 × ₹25 |
| X3 abstention margin | 0.10 vs 0.15 | Not fixed here; calibrated in DAAVA-051. Case 3 does not depend on it. |
| Voice confidence "0.88" | scenario target | Dropped; real scores are shown, whatever they are |
