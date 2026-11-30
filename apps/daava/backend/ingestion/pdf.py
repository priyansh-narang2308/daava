"""PDF text with page numbers (minimal DAAVA-040 for the vertical slice).

Text-layer PDFs only; scanned images need OCR (DAAVA-042) and are reported, not guessed.
"""
from __future__ import annotations

import io
import re

from pypdf import PdfReader

from ..models.erp import normalise_invoice_no

INVOICE_NO = re.compile(r"Invoice\s*No\.?\s*[:\-]?\s*([A-Z]{2,5}\s*/\s*\d{2}\s*-\s*\d{2}\s*/\s*\d{3,6})", re.IGNORECASE)


class NoTextLayer(ValueError):
    pass


def pdf_pages(data: bytes) -> list[str]:
    pages = [p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages]
    if not any(t.strip() for t in pages):
        raise NoTextLayer("PDF has no text layer (scanned?); OCR is DAAVA-042")
    return pages


def find_invoice_numbers(text: str) -> list[tuple[str, str]]:
    """[(normalised invoice no, quote as written)] in order of appearance."""
    return [(normalise_invoice_no(m.group(1)), m.group(0)) for m in INVOICE_NO.finditer(text)]
