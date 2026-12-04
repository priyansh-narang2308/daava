# Financial Correctness: How Daava Ensures Trust

**Core Principle:** Models never compute money.

---

## Three-Layer Verification

### Layer 1: Deterministic Computation Only

```python
# ❌ NEVER: Let LLM compute amounts
llm_response = "The claim amount is ₹1,200"  # DANGEROUS

# ✅ ALWAYS: Decimal arithmetic with explicit rounding
from decimal import Decimal, ROUND_HALF_UP

quantity = Decimal("60")  # cases
rate = Decimal("20.00")   # ₹ per case
amount = (quantity * rate).quantize(Decimal("0.01"), ROUND_HALF_UP)
# Result: Decimal('1200.00') - exact, traceable, auditable
```

**Implementation:**
- `apps/daava/backend/models/money.py` - Decimal-based Money type
- `apps/daava/backend/rules/engine.py` - Rule R-102 (slab calculation)
- Python `decimal` module with `ROUND_HALF_UP` to paise

**Evidence:** Every test with money uses `Decimal`, never floats or LLM outputs

---

### Layer 2: Fail-Closed Verifiers

Six verifiers check every agent output **before** money moves:

| Verifier | What It Checks | Failure Mode |
|---|---|---|
| `verify_totals_recomputed` | Recomputes amount from scratch, compares to dossier | ❌ Mismatch → `ON_HOLD` |
| `verify_evidence_present` | Every rule result cites circular text + page | ❌ Missing → `ON_HOLD` |
| `verify_reply_language` | Reply language matches sender's detected language | ❌ Wrong lang → `ON_HOLD` |
| `verify_reply_matches_dossier` | Reply amounts/SKUs match computed dossier | ❌ Mismatch → `ON_HOLD` |
| `verify_human_approval_gate` | No self-approval; human actor required | ❌ Model bypass → reject |
| `verify_outbound_guard` | Safety classifier + deterministic PII/amount checks | ❌ Unsafe → block |

**Key Design:** Verifiers run **after** agent planning, before human sees output.

**Evidence:**
- Code: `apps/daava/backend/agent/verifiers.py`
- Tests: `apps/daava/backend/tests/test_verifiers.py` (catches tampered amounts)

---

### Layer 3: Human Approval Gates

```
┌─────────────────────────────────────────────────────────┐
│  Claim State Machine                                    │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  DRAFT ──────► PENDING_APPROVAL ──┬──► APPROVED        │
│    ▲              │  (human only)  │                    │
│    │              │                └──► REJECTED        │
│    │              ▼                                      │
│    └──── NEEDS_CLARIFICATION                           │
│                   │                                      │
│                   ▼                                      │
│              ON_HOLD (rule violation)                   │
│                                                          │
│  ⚠️  APPROVED/REJECTED transitions:                     │
│     - Require human actor (models cannot approve)      │
│     - Bound to approval_id + dossier_version           │
│     - Logged in hash-chained audit trail               │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

**High-value claims (≥ ₹25,000):** Require SENIOR approver

**Evidence:**
- Code: `apps/daava/backend/models/claim.py` (state machine)
- Tests: `apps/daava/backend/tests/test_claim_state_machine.py`
- UI: Console shows approval button, requires human click

---

## Comparison: Daava vs Generic LLM Approach

| Aspect | Generic LLM Chatbot | Daava |
|---|---|---|
| **Amount calculation** | LLM output: "The claim is ₹1,200" | Decimal arithmetic: `Decimal("60") * Decimal("20.00")` |
| **Risk** | Hallucination, rounding errors | Exact to paise |
| **Verification** | None (trust LLM) | 6 fail-closed verifiers |
| **Approval** | Auto-generated | Human-only gate |
| **Audit trail** | Chat log | SHA-256 hash chain |
| **Production ready** | ❌ Not for financial ops | ✅ Trust-worthy |

---

## Real Example: Demo Case 1

**Input:** "crunchy bites bada pack 60 peti"

### Step 1: Perception (SIE)
- **Whisper transcription:** ✅ (if voice)
- **Entity extraction:** quantity = 60 cases
- **SKU matching:** bge-m3 → KF-CB-200 (confidence 1.0)

### Step 2: Deterministic Computation
```python
# Rule R-102: Slab calculation
quantity = Decimal("60")        # cases (extracted)
slab = find_slab(60, scheme)    # {min: 50, max: 99, rate: Decimal("20.00")}
amount = quantity * slab.rate   # Decimal("1200.00")
```

### Step 3: Verification
- ✅ `verify_totals_recomputed`: Recomputed ₹1,200 matches dossier
- ✅ `verify_evidence_present`: Cites circular page 2, clause "50-99 cases: ₹20/case"
- ✅ `verify_reply_language`: Hindi input → Hinglish reply
- ✅ `verify_reply_matches_dossier`: Reply says "₹1,200" matching dossier
- ✅ `verify_outbound_guard`: No PII, no unsafe promises
- ✅ `verify_human_approval_gate`: Status = PENDING_APPROVAL (not auto-approved)

### Step 4: Human Decision
- Approver clicks "Approve" in console
- Status → APPROVED
- Approval ID: APR-0001
- Dossier version: SHA-256 hash locked

**Result:** ₹1,200 claim approved, fully auditable

---

## Why This Matters for Competition

### Trust Advantage
- **Judges care:** "Would you trust this with real money?"
- **Daava answer:** Yes - proven deterministic path
- **Competitor risk:** Generic LLM might hallucinate amounts

### Production Readiness
- **Judges care:** "Could this deploy tomorrow?"
- **Daava answer:** Yes - audit trail, human gates, verifiers
- **Competitor risk:** "It's just a demo, wouldn't use for real claims"

### Differentiation
- **Most hackathon projects:** LLM outputs everything
- **Daava:** LLM for perception, deterministic for money
- **Message:** We understand the problem deeply

---

## Evidence Files

| File | Purpose |
|---|---|
| `backend/models/money.py` | Decimal-based Money type |
| `backend/rules/engine.py` | R-101 to R-105 deterministic rules |
| `backend/agent/verifiers.py` | 6 fail-closed verifiers |
| `backend/models/claim.py` | State machine (human-only approval) |
| `backend/store/db.py` | Hash-chained audit log |
| `tests/test_verifiers.py` | Catches tampered amounts |
| `tests/test_claim_state_machine.py` | Illegal transitions rejected |
| `tests/test_rules_engine.py` | Decimal arithmetic tests |

---

## Demo Script

**Show judges:**
1. Run demo case 1 (Hinglish text)
2. Point to console: "Amount computed deterministically"
3. Show verifier checks (all green)
4. Show human approval required
5. Contrast: "Generic chatbot would just output ₹1,200 and hope it's right"

**Key message:** "Models never do the arithmetic" - 5 words, memorable, defensible.

---

**Conclusion:** Daava's financial correctness is **production-level engineering**, not a hackathon shortcut. This is our strongest differentiator.
