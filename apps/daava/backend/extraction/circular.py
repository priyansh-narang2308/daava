"""Scheme-circular PDF field extractor (DAAVA-044).

Deterministic first pass over page text (dates, SKU codes, slab tables, payout basis,
regions, retailer classes) with optional local SIE `extract` entity spans, followed by
grounded span verification (`verify_circular_extraction`, DAAVA-046).
"""
from __future__ import annotations

import datetime as dt
import re
from typing import Any, Iterable

from ..ingestion.pdf import PdfDocument
from ..models.evidence import Provenance, Source
from ..sie.client import Perception
from .verify import CircularExtractionResult, verify_circular_extraction

_DATE_TOKEN = r"(?:\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})"
_VALIDITY_RE = re.compile(
    rf"(Validity\s*:\s*({_DATE_TOKEN}))\s*(to|-|–)\s*({_DATE_TOKEN})(?:[^\n.]*)",
    re.IGNORECASE,
)
_CIRCULAR_ID_RE = re.compile(r"Circular\s*(?:No\.?|ID)?\s*[:#]?\s*([A-Z0-9][A-Z0-9\-/]{3,})", re.IGNORECASE)
_SKU_RE = re.compile(r"\b[A-Z]{2,4}-[A-Z]{2,4}-\d{2,4}(?!-)\b")
_SLAB_RANGE_RE = re.compile(
    r"(\d+)\s*[-–to]+\s*(\d+)\s*(?:cases?|peti)\s*:\s*(?:Rs\.?|₹|INR)\s*([0-9]+(?:\.\d{1,2})?)\s*(?:per\s*case)?",
    re.IGNORECASE,
)
_SLAB_OPEN_RE = re.compile(
    r"(?:(>=|≥)\s*)?(\d+)\s*(?:cases?\s*and\s*above|\+\s*cases?|cases?\s*\+|cases?)\s*:\s*(?:Rs\.?|₹|INR)\s*([0-9]+(?:\.\d{1,2})?)\s*(?:per\s*case)?",
    re.IGNORECASE,
)
_RETAILER_CLASSES = ("general trade", "modern trade", "chemist", "wholesale", "kirana")
_DEFAULT_REGIONS = ("Madhya Pradesh", "Maharashtra", "Gujarat", "Rajasthan", "Uttar Pradesh", "Delhi", "Karnataka")


def _parse_date(s: str) -> dt.date:
    s = " ".join(s.strip().split())
    for fmt in ("%d %b %Y", "%d %B %Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unparseable date: {s!r}")


def _line_containing(text: str, needle: str) -> str | None:
    low = needle.lower()
    for line in text.splitlines():
        if low in line.lower():
            return line.strip()
    return None


def extract_circular(
    doc: PdfDocument,
    *,
    doc_id: str,
    sie: Perception | None = None,
    known_regions: Iterable[str] | None = None,
) -> CircularExtractionResult:
    """Extract and ground all `Scheme` fields from a digital text-layer `PdfDocument`."""
    text = doc.full_text
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    fields: dict[str, Any] = {}
    quotes: dict[str, list[str] | str] = {}
    prov_map: dict[str, Provenance] = {}

    if lines:
        brand_line = re.sub(r"\s*\(fictional\)\s*$", "", lines[0], flags=re.IGNORECASE).strip()
        brand_line = re.sub(r"\s+PVT\.?\s*LTD\.?$", "", brand_line, flags=re.IGNORECASE).strip()
        fields["brand"] = brand_line.title() if brand_line.isupper() else brand_line

    id_m = _CIRCULAR_ID_RE.search(text)
    if id_m:
        fields["id"] = id_m.group(1).strip()
        # Title: line immediately after circular id line when present
        for i, ln in enumerate(lines):
            if id_m.group(1) in ln and i + 1 < len(lines):
                fields["title"] = lines[i + 1]
                break

    val_m = _VALIDITY_RE.search(text)
    if val_m:
        fields["valid_from"] = _parse_date(val_m.group(2))
        fields["valid_to"] = _parse_date(val_m.group(4))
        quotes["valid_from"] = val_m.group(1)
        tail_start = val_m.start(3)
        quotes["valid_to"] = val_m.group(0)[tail_start - val_m.start(0):].strip().rstrip(".")

    # Regions: deterministic list + optional SIE extract verification
    reg_candidates = list(known_regions or _DEFAULT_REGIONS)
    if sie is not None and text.strip():
        spans = sie.extract(text[:1500], ["region", "state", "brand"])
        for sp in spans:
            if sp.label in ("region", "state") and sp.text.strip():
                if sp.text.strip() not in reg_candidates:
                    reg_candidates.append(sp.text.strip())
    found_regions = [r for r in reg_candidates if re.search(rf"\b{re.escape(r)}\b", text, re.IGNORECASE)]
    if found_regions:
        fields["regions"] = found_regions
        app_line = _line_containing(text, found_regions[0])
        if app_line:
            quotes["regions"] = app_line

    found_classes = [c for c in _RETAILER_CLASSES if re.search(rf"\b{re.escape(c)}\b", text, re.IGNORECASE)]
    if found_classes:
        fields["retailer_classes"] = found_classes
        cls_line = _line_containing(text, found_classes[0])
        if cls_line:
            quotes["retailer_classes"] = cls_line

    sku_line = next((ln for ln in lines if "eligible" in ln.lower() and _SKU_RE.search(ln)), None)
    sku_scan_text = sku_line or (text.replace(fields["id"], " ") if fields.get("id") else text)
    skus = list(dict.fromkeys(_SKU_RE.findall(sku_scan_text)))
    if skus:
        fields["eligible_skus"] = skus
        if sku_line:
            quotes["eligible_skus"] = sku_line
        else:
            fallback_ln = next((ln for ln in lines if all(s in ln for s in skus[:2])), None)
            if fallback_ln:
                quotes["eligible_skus"] = fallback_ln

    slabs: list[dict[str, Any]] = []
    slab_quotes: list[str] = []
    for m in _SLAB_RANGE_RE.finditer(text):
        slabs.append({
            "min_qty": int(m.group(1)),
            "max_qty": int(m.group(2)),
            "payout_per_unit": m.group(3),
        })
        slab_quotes.append(m.group(0))
    for m in _SLAB_OPEN_RE.finditer(text):
        # Avoid re-matching the end of a range line already matched above
        if any(m.start() >= rm.start() and m.end() <= rm.end() for rm in _SLAB_RANGE_RE.finditer(text)):
            continue
        slabs.append({
            "min_qty": int(m.group(2)),
            "max_qty": None,
            "payout_per_unit": m.group(3),
        })
        slab_quotes.append(m.group(0))
    if slabs:
        slabs.sort(key=lambda s: s["min_qty"])
        fields["slabs"] = slabs
        quotes["slabs"] = slab_quotes

    inc_line = next(
        (ln for ln in lines if any(k in ln.lower() for k in ("incremental", "marginal", "each slab"))),
        None,
    )
    if inc_line:
        fields["payout_basis"] = "incremental"
        quotes["payout_basis"] = inc_line
    else:
        basis_line = next(
            (ln for ln in lines if "slab reached" in ln.lower() or "flat" in ln.lower()),
            None,
        )
        if basis_line:
            fields["payout_basis"] = "flat"
            quotes["payout_basis"] = basis_line

    return verify_circular_extraction(fields, quotes, doc, doc_id, provenance_map=prov_map)
