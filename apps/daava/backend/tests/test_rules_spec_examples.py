"""DAAVA-008: independent recomputation of every money example in RULES_SPEC.md.

This is a reference oracle, not the rule engine: DAAVA-022…027 implement the
rules and must reproduce these numbers. If the spec's tables change, this file
must change with them.
"""
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

SPEC = Path(__file__).resolve().parents[4] / "docs" / "implementation" / "RULES_SPEC.md"
SLABS = [(20, 49, Decimal(15)), (50, 99, Decimal(20)), (100, None, Decimal(25))]
PAISE = Decimal("0.01")


def rate(q):
    for lo, hi, r in SLABS:
        if q >= lo and (hi is None or q <= hi):
            return r
    return Decimal(0)


def flat(q, already=Decimal(0)):
    return (q * rate(q) - already).quantize(PAISE, ROUND_HALF_UP)


def incremental(q):
    total = Decimal(0)
    for lo, hi, r in SLABS:
        top = q if hi is None else min(q, hi)
        if top >= lo:
            total += (top - lo + 1) * r
    return total.quantize(PAISE, ROUND_HALF_UP)


def eligible(invoiced, credited, claimed_before, claimed):
    available = max(invoiced - credited - claimed_before, 0)
    e = min(claimed, available)
    return e, claimed - e


@pytest.mark.parametrize("row,q,expected", [
    ("102-a", 19, "0.00"), ("102-b", 20, "300.00"), ("102-c", 35, "525.00"),
    ("102-d", 49, "735.00"), ("102-e", 50, "1000.00"), ("102-f", 60, "1200.00"),
    ("102-g", 99, "1980.00"), ("102-h", 100, "2500.00"), ("102-i", 1800, "45000.00"),
])
def test_flat_slab_examples(row, q, expected):
    assert flat(q) == Decimal(expected), row


def test_true_up_and_incremental_and_rounding():
    assert flat(30) == Decimal("450.00")
    assert flat(60, already=flat(30)) == Decimal("750.00")            # 102-j
    assert incremental(60) == Decimal("670.00")                       # 102-k
    assert (3 * Decimal("2.125")).quantize(PAISE, ROUND_HALF_UP) == Decimal("6.38")  # 102-l


@pytest.mark.parametrize("row,args,elig,excess,amount", [
    ("105-a", (60, 0, 0, 60), 60, 0, "1200.00"),
    ("105-b", (60, 0, 0, 70), 60, 10, "1200.00"),
    ("105-c", (60, 20, 0, 60), 40, 20, "600.00"),
    ("105-d", (60, 0, 60, 10), 0, 10, "0.00"),
    ("105-e", (1800, 0, 0, 1800), 1800, 0, "45000.00"),
])
def test_reconciliation_examples(row, args, elig, excess, amount):
    e, x = eligible(*args)
    assert (e, x) == (elig, excess), row
    assert flat(e) == Decimal(amount), row


@pytest.mark.parametrize("total,senior", [
    ("1200.00", False), ("24999.99", False), ("25000.00", True), ("45000.00", True),
])
def test_senior_threshold_inclusive(total, senior):
    assert (Decimal(total) >= Decimal(25000)) is senior


def test_spec_tables_match_oracle():
    """The amounts written in the spec's R-102 table are the ones checked above."""
    text = SPEC.read_text(encoding="utf-8")
    rows = dict(re.findall(r"^\| (102-[a-l]) \|[^|]*\| ₹([\d,]+(?:\.\d\d)?)", text, re.M))
    assert rows["102-f"] == "1,200.00" and rows["102-i"] == "45,000.00"
    assert rows["102-j"] == "750.00" and rows["102-k"] == "670.00" and rows["102-l"] == "6.38"
