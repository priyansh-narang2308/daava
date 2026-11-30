# Scheme rules specification (DAAVA-008)

**Status:** frozen 2026-12-01. Implemented by DAAVA-022…029 and DAAVA-063.

**Official requirement:** "Make the call using the rules and history that apply to your workflow (e.g. credit, stock, policy terms, past payments), and explain why." (Track 1, item 5 → REQ-08, REQ-09).

Every rule below is a **pure, deterministic Python function**: no model, no network, no clock. The worked examples are the test cases (parametrised in DAAVA-022…027). They use the fixture world in DEMO_CASES_SPEC.md: scheme `SCH-KF-2026-11`, slabs 20–49 ₹15, 50–99 ₹20, ≥100 ₹25 per case, window 2026-11-01…30.

Interpretations that are ours, not from any official or scheme text, are marked [ours].

## 0. Conventions

| Topic | Rule |
|---|---|
| Money | `decimal.Decimal` only; floats are rejected at construction (DAAVA-009). Currency INR. |
| Rounding | `ROUND_HALF_UP` to 0.01 (paise), applied **once**, to each line's final amount. Totals are sums of rounded line amounts. |
| Quantity | Whole cases (`int ≥ 0`). A fractional or negative quantity is invalid input: the line becomes unverified and goes to clarification (DAAVA-046); no rule runs on it. |
| Dates | Calendar dates in IST (`datetime.date`). Rules never read the system clock; "today" is the claim's `received_on` date, passed in. |
| Window boundaries | Inclusive at both ends: `valid_from ≤ invoice_date ≤ valid_to`. |
| Invoice numbers | Compared after normalisation: strip whitespace, upper-case, unify separators (`/`, `-`, `_` → `/`). `ntl / 26-27 / 1142` ≡ `NTL/26/27/1142`. |
| Aggregation key | `(retailer, scheme, SKU)`. Slabs apply to the total eligible cases for that key over the window [ours: the circular says "per retailer, per SKU"; a circular that pools SKUs sets `slab_scope = "retailer"`]. |
| GST | **Not added and not deducted.** The entitlement is computed on the base the circular states. If a circular mentions a tax treatment, it must be extracted into `Scheme.tax_treatment`; if present but not parseable, the line is held (`R-102_TAX_UNCLEAR`). This replaces ARCHITECTURE.md's "+ Applicable GST". |

### Result shape

Every rule returns a `RuleResult`:

```
RuleResult(rule_id, outcome, code, params, evidence)
  outcome  ∈ {PASS, NOT_ELIGIBLE, HOLD}
  code     reason-code string (table in §8)
  params   values the explanation template needs (dates, quantities, rates, amounts) — Money/int/date, never text
  evidence EvidenceRef list (circular clause, invoice line, prior claim)
```

- **PASS**: rule satisfied.
- **NOT_ELIGIBLE**: final, no money for this line; nothing for a human to decide (e.g. SKU not in scheme). Shown, not hidden.
- **HOLD**: a human must look (e.g. date outside the window, possible duplicate). No money while held.

## 1. Evaluation order and line/claim outcome

For each claim line `(retailer r, SKU s, claimed_qty, optional invoice refs)`:

1. **R-104** eligibility
2. **R-101** validity window
3. **R-103** duplicates
4. **R-105** ledger reconciliation → `eligible_qty`, `excess_qty`
5. **R-102** slab entitlement on `eligible_qty`
6. **R-106** approval policy (claim level)

**All rules are evaluated even after one fails**, so the dossier shows the full picture (DEMO case 4). Money is computed only when R-104, R-101 and R-103 pass.

Line outcome:

| Condition | Line decision | Line amount |
|---|---|---|
| any rule NOT_ELIGIBLE | `NOT_ELIGIBLE` | 0 |
| else any rule HOLD on the whole line | `HOLD` | 0 (the would-be amount is shown as `held_amount`) |
| else | `ELIGIBLE` | R-102 amount (R-105 may split off an excess part that is HOLD) |

Claim status (feeds the state machine, DAAVA-012):

| Condition | Claim status |
|---|---|
| total eligible amount > 0 | `PENDING_APPROVAL` (held / not-eligible lines listed alongside; approver sees them) |
| total = 0 and at least one HOLD line | `ON_HOLD` |
| total = 0 and every line NOT_ELIGIBLE | `NO_ENTITLEMENT` [ours: terminal, automatic; **DAAVA-012 must add this status**, since `REJECTED` is reserved for a human decision] |

## 2. R-101 Validity window

**Inputs:** `invoice_date` of each invoice line backing the claim; `scheme.valid_from`, `scheme.valid_to`; optional `scheme.claim_deadline`; `claim.received_on`.

**Rule:**
- Invoice lines with `invoice_date` outside `[valid_from, valid_to]` do not count toward quantity.
- If the claim **explicitly references** an invoice dated after `valid_to` → HOLD `R-101_DATE_EXPIRED`; before `valid_from` → HOLD `R-101_NOT_STARTED`.
- If the claim has no explicit reference and **no** backing invoice line falls inside the window → HOLD `R-101_NO_INVOICE_IN_WINDOW`.
- If `claim_deadline` is set and `received_on > claim_deadline` → HOLD `R-101_CLAIM_LATE`.
- Otherwise PASS.

HOLD rather than NOT_ELIGIBLE because brands do extend schemes; a person decides [ours].

| # | Invoice date | Reference | Expected |
|---|---|---|---|
| 101-a | 2026-11-12 | NTL/26-27/1142 | PASS (DEMO case 1) |
| 101-b | 2026-11-01 | explicit | PASS (first day, inclusive) |
| 101-c | 2026-11-30 | explicit | PASS (last day, inclusive) |
| 101-d | 2026-12-01 | NTL/26-27/1290 | HOLD `R-101_DATE_EXPIRED`, params `{invoice_date: 2026-12-01, valid_to: 2026-11-30}` (DEMO case 4) |
| 101-e | 2026-10-31 | explicit | HOLD `R-101_NOT_STARTED` |
| 101-f | claim_deadline 2026-12-15, received 2026-12-16 | — | HOLD `R-101_CLAIM_LATE` |

## 3. R-102 Slab entitlement

**Inputs:** `q` (whole cases, the aggregated eligible quantity from R-105); `scheme.slabs` (sorted, non-overlapping, validated in DAAVA-010); `scheme.payout_basis` ∈ {`flat`, `incremental`}; `already_entitled` for the same aggregation key (approved or pending claims).

**Rule:**

```
rate(q)   = payout_per_case of the slab with min_qty ≤ q ≤ max_qty (max open on the top slab); 0 if q < first min_qty
flat:        gross(q) = q × rate(q)
incremental: gross(q) = Σ over slabs of (cases falling inside that slab) × that slab's rate
amount    = round_half_up(gross(q) − already_entitled, 0.01)
```

- `q` below the first slab → PASS with amount 0 and code `R-102_BELOW_MIN_SLAB` (the line becomes NOT_ELIGIBLE with that code, so the explanation can say how many more cases would qualify).
- **True-up** [ours]: entitlement is computed on the *cumulative* quantity for the key, minus what was already entitled. A retailer who claims 30 cases and later 30 more ends at the 60-case rate, not two 30-case payouts.
- `amount < 0` (cumulative recomputation lower than already paid, e.g. after a credit note) → HOLD `R-102_NEGATIVE_TRUE_UP`; never an automatic claw-back.
- `scheme.tax_treatment` present but unparsed → HOLD `R-102_TAX_UNCLEAR`.

Demo scheme is `flat`. Worked examples (flat unless stated, `already_entitled = 0` unless stated):

| # | q | Expected amount | Note |
|---|---|---|---|
| 102-a | 19 | ₹0, `R-102_BELOW_MIN_SLAB` | boundary below first slab |
| 102-b | 20 | ₹300.00 | 20 × 15 |
| 102-c | 35 | ₹525.00 | DEMO case 2 |
| 102-d | 49 | ₹735.00 | top of slab 1 |
| 102-e | 50 | ₹1,000.00 | bottom of slab 2 |
| 102-f | 60 | ₹1,200.00 | DEMO case 1 |
| 102-g | 99 | ₹1,980.00 | top of slab 2 |
| 102-h | 100 | ₹2,500.00 | bottom of slab 3 |
| 102-i | 1,800 | ₹45,000.00 | DEMO case 5 |
| 102-j | 60, `already_entitled` ₹450.00 | ₹750.00 | true-up: earlier 30-case claim, now cumulative 60 |
| 102-k | 60, **incremental** | ₹670.00 | cases 1–19 → ₹0; 20–49 (30) × ₹15 = ₹450; 50–60 (11) × ₹20 = ₹220 |
| 102-l | 3 cases at a rate of ₹2.125 | ₹6.38 | rounding: 6.375 → 6.38 (HALF_UP) |

Under `incremental`, cases below the first slab threshold earn nothing and each later case earns its own slab's rate.

## 4. R-103 Duplicates

**Inputs:** the claim's explicit invoice-line references (normalised); the store's claim lines in status `PENDING_APPROVAL`, `APPROVED`, `SUBMITTED`; ledger credit notes that reference invoice lines.

**Rule:**
- A referenced invoice line already on another live claim → HOLD `R-103_DUPLICATE_CLAIM`, evidence = that claim id.
- A referenced invoice line already settled by a credit note in the ledger → HOLD `R-103_ALREADY_CREDITED`.
- The same inbound message processed twice is **not** a rule outcome: the pipeline is idempotent on message id (DAAVA-056) and returns the existing claim.
- Quantity-level double counting without explicit references is handled by R-105 (`already_claimed`), not here.

| # | Situation | Expected |
|---|---|---|
| 103-a | Claim references `NTL/26-27/1142`, no other claim uses it | PASS |
| 103-b | Same reference written `ntl / 26-27 / 1142` while claim C-0001 (PENDING_APPROVAL) already has it | HOLD `R-103_DUPLICATE_CLAIM`, evidence C-0001 |
| 103-c | Reference to a line the ledger shows credited by a credit note | HOLD `R-103_ALREADY_CREDITED` |
| 103-d | Previous claim on that line was `REJECTED` by a human | PASS (rejected claims do not block) |

## 5. R-104 Eligibility

**Inputs:** matched retailer (region, class) and SKU; the scheme's region, retailer classes, eligible SKU list.

**Rule:** checked in this order, first failure wins:
1. SKU not in `scheme.eligible_skus` → NOT_ELIGIBLE `R-104_SKU_NOT_ELIGIBLE`, params `{sku}`.
2. Retailer region not in `scheme.regions` → NOT_ELIGIBLE `R-104_REGION_NOT_ELIGIBLE`.
3. Retailer class not in `scheme.retailer_classes` → NOT_ELIGIBLE `R-104_CLASS_NOT_ELIGIBLE`.
4. Otherwise PASS.

An **unmatched** retailer or SKU never reaches this rule: matching abstains first (DAAVA-050) and the agent asks.

| # | Situation | Expected |
|---|---|---|
| 104-a | `R-01`, `KF-CB-200` | PASS |
| 104-b | `KF-MM-150` (not in scheme) | NOT_ELIGIBLE `R-104_SKU_NOT_ELIGIBLE`, params `{sku: KF-MM-150}` |
| 104-c | retailer in Gujarat | NOT_ELIGIBLE `R-104_REGION_NOT_ELIGIBLE` |
| 104-d | modern-trade retailer, scheme general-trade only | NOT_ELIGIBLE `R-104_CLASS_NOT_ELIGIBLE` |

## 6. R-105 Ledger reconciliation

**Inputs:** `claimed_qty`; ledger invoice lines for the aggregation key inside the window (after R-101); `credited_qty` (credit notes); `already_claimed_qty` (live claims for the same key).

**Rule:**

```
available    = invoiced_in_window − credited_qty − already_claimed_qty   (floored at 0)
eligible_qty = min(claimed_qty, available)
excess_qty   = claimed_qty − eligible_qty
```

- `excess_qty = 0` → PASS.
- `excess_qty > 0` and `eligible_qty > 0` → partial fill: PASS for `eligible_qty`, and a separate HOLD part `R-105_OVER_CLAIM` with params `{claimed, invoiced, available, excess}`.
- `available = 0` → whole line HOLD `R-105_NOTHING_AVAILABLE`.
- **Distributor-initiated runs** (DEMO case 5, no claimed quantity): `claimed_qty := available`.

| # | invoiced | credited | already claimed | claimed | eligible / excess | Expected |
|---|---|---|---|---|---|---|
| 105-a | 60 | 0 | 0 | 60 | 60 / 0 | PASS → R-102 ₹1,200 (DEMO case 1) |
| 105-b | 60 | 0 | 0 | 70 | 60 / 10 | partial: ₹1,200 payable + HOLD `R-105_OVER_CLAIM` excess 10 |
| 105-c | 60 | 20 | 0 | 60 | 40 / 20 | partial: 40 × ₹15 = ₹600 payable + HOLD excess 20 |
| 105-d | 60 | 0 | 60 | 10 | 0 / 10 | HOLD `R-105_NOTHING_AVAILABLE` |
| 105-e | 1,800 | 0 | 0 | — (run) | 1,800 / 0 | PASS → ₹45,000 (DEMO case 5) |

## 7. R-106 Human-approval policy

**Official requirement:** "Anything that commits money waits for a person to approve it." (REQ-12)

**Rule (claim level):**
- Claim total > ₹0 → status `PENDING_APPROVAL`, `approval_level = STANDARD`.
- Claim total ≥ `DAAVA_SENIOR_APPROVAL_INR` (default **₹25,000** [ours]) → `approval_level = SENIOR`.
- `APPROVED` is reachable only through an approval record with a human approver id; the approver cannot be the system or the planner. There is no bypass flag, including in development.
- An approval covers the exact dossier version it was given; if the claim changes afterwards, approval is void and the claim returns to `PENDING_APPROVAL`.

| # | Claim total | Expected |
|---|---|---|
| 106-a | ₹0 | no approval request (status from §1) |
| 106-b | ₹1,200.00 | PENDING_APPROVAL, STANDARD (DEMO case 1) |
| 106-c | ₹24,999.99 | PENDING_APPROVAL, STANDARD |
| 106-d | ₹25,000.00 | PENDING_APPROVAL, SENIOR (inclusive) |
| 106-e | ₹45,000.00 | PENDING_APPROVAL, SENIOR (DEMO case 5) |

## 8. Reason codes

| Code | Rule | Outcome | Explanation must mention |
|---|---|---|---|
| `R-101_DATE_EXPIRED` | R-101 | HOLD | invoice date, scheme end date |
| `R-101_NOT_STARTED` | R-101 | HOLD | invoice date, scheme start date |
| `R-101_NO_INVOICE_IN_WINDOW` | R-101 | HOLD | scheme window |
| `R-101_CLAIM_LATE` | R-101 | HOLD | received date, claim deadline |
| `R-102_BELOW_MIN_SLAB` | R-102 | NOT_ELIGIBLE | quantity, first slab minimum, cases short |
| `R-102_NEGATIVE_TRUE_UP` | R-102 | HOLD | recomputed vs already entitled |
| `R-102_TAX_UNCLEAR` | R-102 | HOLD | the circular clause |
| `R-103_DUPLICATE_CLAIM` | R-103 | HOLD | invoice ref, existing claim id |
| `R-103_ALREADY_CREDITED` | R-103 | HOLD | invoice ref, credit note ref |
| `R-104_SKU_NOT_ELIGIBLE` | R-104 | NOT_ELIGIBLE | SKU name, scheme's eligible list |
| `R-104_REGION_NOT_ELIGIBLE` | R-104 | NOT_ELIGIBLE | retailer region, scheme regions |
| `R-104_CLASS_NOT_ELIGIBLE` | R-104 | NOT_ELIGIBLE | retailer class, scheme classes |
| `R-105_OVER_CLAIM` | R-105 | HOLD (excess part) | claimed, invoiced, available |
| `R-105_NOTHING_AVAILABLE` | R-105 | HOLD | invoiced, credited, already claimed |
| `R-105_INVOICE_NOT_IN_LEDGER` | R-105 | HOLD | the invoice numbers the claimant named (added 2026-12-01 in DAAVA-022…028: a named invoice that is not in the books for this party and SKU) |
| `R-102_NO_QUANTITY` | R-102 | PASS, ₹0 | nothing reconciled, so no slab applies (added 2026-12-01; the line is held by R-105) |

Explanations (DAAVA-029) are templates over `params` and evidence quotes; numbers are inserted from the `RuleResult`, never written by a model.

## 9. Verification of the worked examples

Every amount in this file was recomputed independently with a short Decimal script before freezing (`apps/daava/backend/tests/test_rules_spec_examples.py`, part of the check gate). A first draft of row 102-k had a wrong value; the script caught it and the row now shows the corrected ₹670.00.

## 10. Mapping to earlier documents

| Earlier doc | Their rule | Here |
|---|---|---|
| ARCHITECTURE.md R-101 date window | same idea | R-101 (+ explicit-reference, not-started, claim-deadline cases) |
| ARCHITECTURE.md R-102 tiers (50 → ₹15, 100 → ₹25) | different slabs | R-102 with the DEMO_CASES_SPEC slabs |
| ARCHITECTURE.md R-103 duplicates | same idea | R-103 |
| ARCHITECTURE.md R-104 "Claim Amount + Applicable GST" | calculation + GST | calculation is R-102; GST not added (§0); **R-104 is now eligibility**, as in TASK_BACKLOG |
| — | — | R-105 reconciliation, R-106 approval are new |
