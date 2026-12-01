"""PDF text with page numbers, char spans, SHA-256, and scanned-PDF detection (DAAVA-040).

Text-layer PDFs only; scanned images need OCR (DAAVA-042) and are reported, not guessed.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass

from pypdf import PdfReader

from ..models.erp import normalise_invoice_no
from ..models.evidence import sha256_hex

INVOICE_NO = re.compile(r"Invoice\s*No\.?\s*[:\-]?\s*([A-Z]{2,5}\s*/\s*\d{2}\s*-\s*\d{2}\s*/\s*\d{3,6})", re.IGNORECASE)
MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MiB hard limit


class NoTextLayer(ValueError):
    pass


class InvalidPdfError(ValueError):
    pass


@dataclass(frozen=True)
class PdfPage:
    page: int
    text: str
    char_start: int
    char_end: int


@dataclass(frozen=True)
class PdfDocument:
    sha256: str
    pages: tuple[PdfPage, ...]
    full_text: str
    needs_ocr: bool = False

    def locate_span(self, quote: str) -> tuple[int, int, int] | None:
        """Return (1-based page number, page_char_start, page_char_end) for exact `quote`."""
        for p in self.pages:
            idx = p.text.find(quote)
            if idx >= 0:
                return p.page, idx, idx + len(quote)
        return None


def validate_pdf_bytes(data: bytes, *, max_bytes: int = MAX_PDF_BYTES) -> None:
    if len(data) > max_bytes:
        raise InvalidPdfError(f"PDF exceeds {max_bytes} byte limit ({len(data)} bytes)")
    if not data.lstrip()[:5].startswith(b"%PDF-"):
        raise InvalidPdfError("Payload does not start with %PDF- signature")


def ingest_pdf(data: bytes, *, max_bytes: int = MAX_PDF_BYTES, allow_scanned: bool = False) -> PdfDocument:
    """Extract text page-by-page with offsets and SHA-256; flag scanned PDFs as `needs_ocr`."""
    validate_pdf_bytes(data, max_bytes=max_bytes)
    digest = sha256_hex(data)
    try:
        reader = PdfReader(io.BytesIO(data))
        pages: list[PdfPage] = []
        chunks: list[str] = []
        cursor = 0
        for idx, page in enumerate(reader.pages, 1):
            txt = page.extract_text() or ""
            if chunks:
                cursor += 1  # '\n' separator
            start = cursor
            end = start + len(txt)
            pages.append(PdfPage(page=idx, text=txt, char_start=start, char_end=end))
            chunks.append(txt)
            cursor = end
    except Exception as exc:
        raise InvalidPdfError(f"Unreadable PDF payload: {exc}") from exc
    full_text = "\n".join(chunks)
    if not full_text.strip():
        if allow_scanned:
            return PdfDocument(sha256=digest, pages=tuple(pages), full_text="", needs_ocr=True)
        raise NoTextLayer("PDF has no text layer (scanned?); OCR is DAAVA-042")
    return PdfDocument(sha256=digest, pages=tuple(pages), full_text=full_text, needs_ocr=False)


def pdf_pages(data: bytes) -> list[str]:
    doc = ingest_pdf(data, allow_scanned=False)
    return [p.text for p in doc.pages]


def find_invoice_numbers(text: str) -> list[tuple[str, str]]:
    """[(normalised invoice no, quote as written)] in order of appearance."""
    return [(normalise_invoice_no(m.group(1)), m.group(0)) for m in INVOICE_NO.finditer(text)]
