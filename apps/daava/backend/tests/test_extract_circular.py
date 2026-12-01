"""Tests for automated scheme circular extraction and POST /circulars/extract (DAAVA-044)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from fastapi.testclient import TestClient

from apps.daava.backend.api.app import build_app
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.extraction.circular import extract_circular
from apps.daava.backend.ingestion.pdf import ingest_pdf
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.models.money import Money
from apps.daava.backend.models.scheme import EVIDENCED_FIELDS, PayoutBasis
from apps.daava.backend.sie.client import FakeSIE
from apps.daava.scripts.make_fixtures import pdf_bytes

DATA = Path(__file__).resolve().parents[2] / "data"


def test_extract_circular_matches_gold_truth_fixture():
    pdf_raw = (DATA / "circulars" / "SCH-KF-2026-11.pdf").read_bytes()
    truth = json.loads((DATA / "circulars" / "SCH-KF-2026-11.truth.json").read_text(encoding="utf-8"))

    doc = ingest_pdf(pdf_raw)
    result = extract_circular(doc, doc_id=truth["id"])

    assert result.status == "VERIFIED", f"errors={result.errors} unverified={result.unverified_fields}"
    assert result.unverified_fields == ()
    assert result.scheme is not None

    scheme = result.scheme
    assert scheme.id == truth["id"]
    assert scheme.brand == truth["brand"]
    assert scheme.title == truth["title"]
    assert scheme.valid_from == dt.date.fromisoformat(truth["valid_from"])
    assert scheme.valid_to == dt.date.fromisoformat(truth["valid_to"])
    assert scheme.regions == frozenset(r.lower() for r in truth["regions"])
    assert scheme.retailer_classes == frozenset(c.lower() for c in truth["retailer_classes"])
    assert scheme.eligible_skus == frozenset(s.upper() for s in truth["eligible_skus"])
    assert scheme.payout_basis == PayoutBasis(truth["payout_basis"])
    assert [(s.min_qty, s.max_qty, s.payout_per_unit) for s in scheme.slabs] == [
        (s["min_qty"], s["max_qty"], Money(str(s["payout_per_unit"]))) for s in truth["slabs"]
    ]
    for fname in EVIDENCED_FIELDS:
        refs = scheme.field_evidence[fname]
        assert refs, f"missing evidence for {fname}"
        for ref in refs:
            assert ref.matches(doc.full_text)


def test_extract_circular_handles_incremental_slabs_and_sie_regions():
    custom_pdf = pdf_bytes([
        "SURYA SNACKS PVT. LTD.",
        "Trade Scheme Circular No. SCH-SS-2026-03",
        "Winter Incremental Growth Scheme",
        "1. Validity: 2026-12-01 to 2026-12-31 inclusive.",
        "2. Applicable to wholesale and general trade outlets in Telangana.",
        "3. Eligible SKUs: KF-CB-200, KF-CW-060.",
        "4. 10-29 cases: INR 12 per case",
        "   30+ cases: INR 18 per case",
        "5. Payout is incremental across each slab reached.",
    ])
    doc = ingest_pdf(custom_pdf)
    result = extract_circular(doc, doc_id="SCH-SS-2026-03", known_regions=["Telangana"])
    assert result.status == "VERIFIED", result.errors
    assert result.scheme is not None
    assert result.scheme.id == "SCH-SS-2026-03"
    assert result.scheme.payout_basis == PayoutBasis.INCREMENTAL
    assert result.scheme.regions == frozenset({"telangana"})
    assert result.scheme.retailer_classes == frozenset({"general trade", "wholesale"})
    assert len(result.scheme.slabs) == 2


def test_post_circulars_extract_endpoint_verifies_valid_and_rejects_bad_payloads():
    app = build_app(Daava(load_world(DATA), FakeSIE()), "test-secret", env_name="development")
    client = TestClient(app)

    good_pdf = (DATA / "circulars" / "SCH-KF-2026-11.pdf").read_bytes()
    resp = client.post(
        "/circulars/extract?doc_id=SCH-KF-2026-11",
        content=good_pdf,
        headers={"Content-Type": "application/pdf"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "VERIFIED"
    assert body["scheme"]["id"] == "SCH-KF-2026-11"
    assert len(body["scheme"]["slabs"]) == 3

    bad = client.post("/circulars/extract", content=b"plain text", headers={"Content-Type": "application/pdf"})
    assert bad.status_code == 400
