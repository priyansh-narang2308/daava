"""Tests for page-aware PDF ingestion, spans, SHA-256, limits, and scanned PDFs (DAAVA-040)."""
from __future__ import annotations

import io
from pathlib import Path

from pypdf import PdfReader, PdfWriter
import pytest

from apps.daava.backend.ingestion.pdf import (
    InvalidPdfError,
    NoTextLayer,
    ingest_pdf,
    pdf_pages,
)
from apps.daava.backend.models.evidence import sha256_hex
from apps.daava.scripts.make_fixtures import pdf_bytes

DATA = Path(__file__).resolve().parents[2] / "data"


def _two_page_pdf(page1: list[str], page2: list[str]) -> bytes:
    w = PdfWriter()
    for page_lines in (page1, page2):
        r = PdfReader(io.BytesIO(pdf_bytes(page_lines)))
        w.add_page(r.pages[0])
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def _blank_pdf() -> bytes:
    w = PdfWriter()
    w.add_blank_page(width=595, height=842)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def test_ingest_pdf_returns_pages_offsets_and_sha256():
    raw = _two_page_pdf(
        ["KURKURI FOODS PVT. LTD.", "Page one marker ALPHA"],
        ["Continuation BETA", "Invoice No. NTL/26-27/1290"],
    )
    doc = ingest_pdf(raw)
    assert doc.sha256 == sha256_hex(raw)
    assert not doc.needs_ocr
    assert len(doc.pages) == 2
    assert doc.pages[0].page == 1
    assert doc.pages[1].page == 2
    assert doc.pages[0].char_start == 0
    assert doc.pages[1].char_start > doc.pages[0].char_end

    loc1 = doc.locate_span("ALPHA")
    loc2 = doc.locate_span("NTL/26-27/1290")
    assert loc1 is not None and loc1[0] == 1
    assert loc2 is not None and loc2[0] == 2
    assert doc.pages[loc2[0] - 1].text[loc2[1]:loc2[2]] == "NTL/26-27/1290"


def test_ingest_pdf_rejects_non_pdf_and_oversize_bytes():
    with pytest.raises(InvalidPdfError, match="%PDF-"):
        ingest_pdf(b"not a pdf payload")

    with pytest.raises(InvalidPdfError, match="Unreadable"):
        ingest_pdf(b"%PDF-1.4\ncompletely broken body")

    raw = (DATA / "circulars" / "SCH-KF-2026-11.pdf").read_bytes()
    with pytest.raises(InvalidPdfError, match="limit"):
        ingest_pdf(raw, max_bytes=128)


def test_scanned_pdf_flags_needs_ocr_without_guessing():
    blank = _blank_pdf()
    with pytest.raises(NoTextLayer):
        pdf_pages(blank)
    doc = ingest_pdf(blank, allow_scanned=True)
    assert doc.needs_ocr is True
    assert doc.full_text == ""
    assert doc.locate_span("anything") is None
