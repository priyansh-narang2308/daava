"""Tests for grounded extraction verification and hallucination rejection (DAAVA-046)."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from apps.daava.backend.extraction.verify import (
    verify_circular_extraction,
    verify_claim_line_math,
    verify_quote_in_doc,
)
from apps.daava.backend.ingestion.pdf import ingest_pdf
from apps.daava.backend.models.money import Money

DATA = Path(__file__).resolve().parents[2] / "data"


def _doc():
    return ingest_pdf((DATA / "circulars" / "SCH-KF-2026-11.pdf").read_bytes())


def _base_fields_and_quotes():
    fields = {
        "id": "SCH-KF-2026-11",
        "brand": "Kurkuri Foods",
        "title": "Kurkuri Winter Volume Scheme",
        "valid_from": dt.date(2026, 11, 1),
        "valid_to": dt.date(2026, 11, 30),
        "regions": ["Madhya Pradesh"],
        "retailer_classes": ["general trade"],
        "eligible_skus": ["KF-CB-200", "KF-CB-075", "KF-CW-060"],
        "payout_basis": "flat",
        "slabs": [
            {"min_qty": 20, "max_qty": 49, "payout_per_unit": "15"},
            {"min_qty": 50, "max_qty": 99, "payout_per_unit": "20"},
            {"min_qty": 100, "max_qty": None, "payout_per_unit": "25"},
        ],
    }
    quotes = {
        "valid_from": "Validity: 01 Nov 2026",
        "valid_to": "to 30 Nov 2026, both days inclusive",
        "regions": "Applicable to general trade retailers in Madhya Pradesh.",
        "retailer_classes": "Applicable to general trade retailers in Madhya Pradesh.",
        "eligible_skus": "Eligible SKUs: KF-CB-200, KF-CB-075, KF-CW-060.",
        "payout_basis": "All cases are paid at the rate of the slab reached.",
        "slabs": [
            "20-49 cases: Rs 15 per case",
            "50-99 cases: Rs 20 per case",
            "100 cases and above: Rs 25 per case",
        ],
    }
    return fields, quotes


def test_verify_rejects_hallucinated_slab_amount():
    doc = _doc()
    fields, quotes = _base_fields_and_quotes()
    fields["slabs"][2]["payout_per_unit"] = "99"  # Not in PDF (PDF says Rs 25)
    res = verify_circular_extraction(fields, quotes, doc, "SCH-KF-2026-11")
    assert res.status == "NEEDS_REVIEW"
    assert res.scheme is None
    assert "slabs" in res.unverified_fields


def test_verify_rejects_fabricated_quote_or_wrong_sku():
    doc = _doc()
    fields, quotes = _base_fields_and_quotes()
    quotes["regions"] = "Applicable to Karnataka wholesale."  # Quote absent from PDF
    fields["eligible_skus"].append("KF-FAKE-999")
    res = verify_circular_extraction(fields, quotes, doc, "SCH-KF-2026-11")
    assert res.status == "NEEDS_REVIEW"
    assert "regions" in res.unverified_fields
    assert "eligible_skus" in res.unverified_fields


def test_verify_rejects_invalid_date_order():
    doc = _doc()
    fields, quotes = _base_fields_and_quotes()
    fields["valid_from"] = dt.date(2026, 11, 30)
    fields["valid_to"] = dt.date(2026, 11, 1)
    quotes["valid_from"] = "30 Nov 2026"
    quotes["valid_to"] = "01 Nov 2026"
    res = verify_circular_extraction(fields, quotes, doc, "SCH-KF-2026-11")
    assert res.status == "NEEDS_REVIEW"
    assert res.scheme is None
    assert any("valid_from" in err for err in res.errors)


def test_verify_quote_in_doc_sets_page_and_offsets():
    doc = _doc()
    ref = verify_quote_in_doc("SCH-KF-2026-11", doc, "20-49 cases: Rs 15 per case")
    assert ref is not None
    assert ref.page == 1
    assert ref.char_start is not None and ref.char_end is not None
    assert ref.matches(doc.full_text)
    assert verify_quote_in_doc("SCH-KF-2026-11", doc, "Non-existent span") is None


def test_verify_claim_line_math():
    assert verify_claim_line_math(100, Money("25"), Money("2500")) is True
    assert verify_claim_line_math(100, Money("25"), Money("3000")) is False
    assert verify_claim_line_math(None, Money("25"), Money("2500")) is True
