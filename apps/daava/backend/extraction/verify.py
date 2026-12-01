"""Grounded extraction verifier (DAAVA-046).

Rejects any extracted field whose value cannot be traced verbatim (or numerically/by date)
back to its cited source span inside the document. Arithmetic discrepancies and invalid
date/slab orders flag `unverified` instead of silently altering values.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Any

from ..ingestion.pdf import PdfDocument
from ..models.evidence import EvidenceRef, Provenance, Source
from ..models.money import Money
from ..models.scheme import EVIDENCED_FIELDS, PayoutBasis, Scheme, Slab

_NUM_RE = re.compile(r"\d+(?:\.\d{1,2})?")
_CURRENCY_NUM_RE = re.compile(r"(?:Rs\.?|₹|INR)\s*([0-9]+(?:\.\d{1,2})?)", re.IGNORECASE)


@dataclass(frozen=True)
class CircularExtractionResult:
    status: str  # "VERIFIED" | "NEEDS_REVIEW"
    scheme: Scheme | None
    fields: dict[str, Any]
    evidence: dict[str, tuple[EvidenceRef, ...]]
    unverified_fields: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Serialize extraction result, grounded evidence spans, and verified scheme to JSON-safe dicts."""
        return {
            "status": self.status,
            "unverified_fields": list(self.unverified_fields),
            "errors": list(self.errors),
            "evidence": {
                k: [_evidence_to_dict(r) for r in refs] for k, refs in self.evidence.items()
            },
            "scheme": _scheme_to_dict(self.scheme) if self.scheme is not None else None,
        }


def _evidence_to_dict(ref: EvidenceRef) -> dict[str, Any]:
    return {
        "doc_id": ref.doc_id,
        "sha256": ref.sha256,
        "quote": ref.quote,
        "page": ref.page,
        "char_start": ref.char_start,
        "char_end": ref.char_end,
        "source": ref.provenance.source.value,
        "model": ref.provenance.model,
    }


def _scheme_to_dict(scheme: Scheme) -> dict[str, Any]:
    return {
        "id": scheme.id,
        "brand": scheme.brand,
        "title": scheme.title,
        "valid_from": scheme.valid_from.isoformat(),
        "valid_to": scheme.valid_to.isoformat(),
        "claim_deadline": scheme.claim_deadline.isoformat() if scheme.claim_deadline else None,
        "regions": sorted(scheme.regions),
        "retailer_classes": sorted(scheme.retailer_classes),
        "eligible_skus": sorted(scheme.eligible_skus),
        "payout_basis": scheme.payout_basis.value,
        "slabs": [
            {
                "min_qty": s.min_qty,
                "max_qty": s.max_qty,
                "payout_per_unit": str(s.payout_per_unit.amount),
            }
            for s in scheme.slabs
        ],
    }


def verify_claim_line_math(claimed_qty: int | None, rate: Money | None, stated_total: Money | None) -> bool:
    """Check `qty * rate == total` when all three are present; False on mismatch."""
    if claimed_qty is None or rate is None or stated_total is None:
        return True
    return (rate * claimed_qty).rounded() == stated_total.rounded()


def verify_quote_in_doc(
    doc_id: str,
    doc: PdfDocument,
    quote: str,
    *,
    provenance: Provenance | None = None,
) -> EvidenceRef | None:
    """Build an `EvidenceRef` anchored to `doc.full_text` and page number, or None if ungrounded."""
    if not quote or doc.needs_ocr or quote not in doc.full_text:
        return None
    loc = doc.locate_span(quote)
    page_no = loc[0] if loc is not None else 1
    return EvidenceRef.from_text(
        doc_id,
        doc.full_text,
        quote,
        page=page_no,
        provenance=provenance or Provenance(source=Source.DOCUMENT),
    )


def _nums_in(text: str) -> set[str]:
    return {m.lstrip("0") or "0" for m in _NUM_RE.findall(text)}


def _field_matches_quote(field_name: str, value: Any, quote: str | list[str]) -> bool:
    if field_name == "slabs":
        slab_quotes = [quote] if isinstance(quote, str) else list(quote)
        if not slab_quotes:
            return False
        for s in value:
            min_q = str(s["min_qty"] if isinstance(s, dict) else s.min_qty)
            max_q = s["max_qty"] if isinstance(s, dict) else s.max_qty
            rate = str(s["payout_per_unit"] if isinstance(s, dict) else s.payout_per_unit.amount)
            rate_norm = str(int(float(rate))) if float(rate).is_integer() else rate
            matched_one = False
            for sq in slab_quotes:
                q_nums = _nums_in(sq)
                rate_nums = {r.lstrip("0") or "0" for r in _CURRENCY_NUM_RE.findall(sq)} or q_nums
                has_max = max_q is None or str(max_q) in q_nums
                if min_q in q_nums and has_max and (rate in rate_nums or rate_norm in rate_nums):
                    matched_one = True
                    break
            if not matched_one:
                return False
        return True
    q_str = quote if isinstance(quote, str) else " ".join(quote)
    q_low = q_str.lower()
    if field_name in ("valid_from", "valid_to"):
        d = value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))
        day_forms = {f"{d.day:02d}", str(d.day)}
        month_abbr = d.strftime("%b").lower()
        return str(d.year) in q_low and (month_abbr in q_low or f"{d.month:02d}" in q_low) and any(
            df in q_low for df in day_forms
        )
    if field_name in ("regions", "retailer_classes"):
        items = list(value)
        return bool(items) and all(str(item).lower() in q_low for item in items)
    if field_name == "eligible_skus":
        items = list(value)
        return bool(items) and all(str(item).upper() in q_str.upper() for item in items)
    if field_name == "payout_basis":
        val = value.value if isinstance(value, PayoutBasis) else str(value).lower()
        if val == "flat":
            return any(k in q_low for k in ("flat", "slab reached", "all cases are paid at the rate"))
        if val == "incremental":
            return "incremental" in q_low or "each slab" in q_low
        return val in q_low
    return True


def verify_circular_extraction(
    fields: dict[str, Any],
    quotes: dict[str, list[str] | str],
    doc: PdfDocument,
    doc_id: str,
    *,
    provenance_map: dict[str, Provenance] | None = None,
) -> CircularExtractionResult:
    """Verify extracted circular fields against `doc` and construct a validated `Scheme`."""
    unverified: list[str] = []
    errors: list[str] = []
    evidence: dict[str, tuple[EvidenceRef, ...]] = {}
    prov_map = provenance_map or {}

    for req in ("id", "brand", *EVIDENCED_FIELDS):
        if not fields.get(req):
            unverified.append(req)
            errors.append(f"missing extracted value for {req}")

    for fname in EVIDENCED_FIELDS:
        raw_quotes = quotes.get(fname)
        q_list = [raw_quotes] if isinstance(raw_quotes, str) else list(raw_quotes or [])
        if fname in unverified:
            continue
        refs: list[EvidenceRef] = []
        for q in q_list:
            ref = verify_quote_in_doc(doc_id, doc, q, provenance=prov_map.get(fname))
            if ref is not None:
                refs.append(ref)
        matched = (
            _field_matches_quote(fname, fields[fname], [r.quote for r in refs])
            if fname == "slabs"
            else _field_matches_quote(fname, fields[fname], " ".join(r.quote for r in refs))
        )
        if not refs or not matched:
            unverified.append(fname)
            errors.append(f"{fname} not grounded in cited span")
        else:
            evidence[fname] = tuple(refs)

    if unverified:
        return CircularExtractionResult(
            status="NEEDS_REVIEW",
            scheme=None,
            fields=fields,
            evidence=evidence,
            unverified_fields=tuple(dict.fromkeys(unverified)),
            errors=tuple(errors),
        )

    try:
        slabs = tuple(
            s if isinstance(s, Slab) else Slab(
                min_qty=int(s["min_qty"]),
                max_qty=None if s.get("max_qty") is None else int(s["max_qty"]),
                payout_per_unit=Money(str(s["payout_per_unit"])),
            )
            for s in fields["slabs"]
        )
        scheme = Scheme(
            id=str(fields["id"]),
            brand=str(fields["brand"]),
            title=str(fields.get("title") or ""),
            valid_from=fields["valid_from"],
            valid_to=fields["valid_to"],
            claim_deadline=fields.get("claim_deadline"),
            regions=frozenset(fields["regions"]),
            retailer_classes=frozenset(fields["retailer_classes"]),
            eligible_skus=frozenset(fields["eligible_skus"]),
            slabs=slabs,
            payout_basis=PayoutBasis(fields["payout_basis"]),
            field_evidence=evidence,
        )
    except Exception as exc:  # noqa: BLE001 - surface schema validation failures cleanly
        return CircularExtractionResult(
            status="NEEDS_REVIEW",
            scheme=None,
            fields=fields,
            evidence=evidence,
            unverified_fields=tuple(dict.fromkeys(unverified)),
            errors=tuple([*errors, str(exc)]),
        )

    return CircularExtractionResult(
        status="VERIFIED",
        scheme=scheme,
        fields=fields,
        evidence=evidence,
    )
