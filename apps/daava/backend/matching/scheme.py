"""Deterministic scheme circular resolver (DAAVA-049).

Filters circulars by SKU eligibility, party region/retailer class, and invoice or
claim date window overlap before abstaining on genuine multi-scheme ties.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Iterable

from ..models.erp import InvoiceLine, Party
from ..models.scheme import Scheme
from .matcher import Outcome


@dataclass(frozen=True)
class SchemeResolution:
    outcome: Outcome
    scheme: Scheme | None
    candidates: tuple[Scheme, ...]
    reason: str


def resolve_scheme(
    schemes: Iterable[Scheme],
    *,
    sku_code: str,
    party: Party | None = None,
    invoice_lines: Iterable[InvoiceLine] = (),
    claim_date: dt.date | None = None,
) -> SchemeResolution:
    """Select the governing `Scheme` deterministically, or abstain when multiple schemes tie."""
    all_schemes = list(schemes)
    if not all_schemes:
        return SchemeResolution(Outcome.NO_MATCH, None, (), "no schemes configured")

    norm_sku = sku_code.strip().upper()
    sku_matches = [s for s in all_schemes if norm_sku in s.eligible_skus]
    if not sku_matches:
        # Preserve single-scheme fallback so R-104 emits structured NOT_ELIGIBLE reason codes
        if len(all_schemes) == 1:
            return SchemeResolution(
                Outcome.MATCH,
                all_schemes[0],
                (all_schemes[0],),
                f"single scheme {all_schemes[0].id} selected for R-104 eligibility check",
            )
        return SchemeResolution(Outcome.NO_MATCH, None, (), f"no scheme lists SKU {norm_sku}")

    pool = sku_matches
    if party is not None:
        party_matches = [
            s for s in pool if party.region in s.regions and party.retailer_class in s.retailer_classes
        ]
        if party_matches:
            pool = party_matches

    lines = list(invoice_lines)
    if len(pool) > 1 and lines:
        date_matches = [s for s in pool if any(s.in_window(ln.invoice_date) for ln in lines)]
        if date_matches:
            pool = date_matches

    if len(pool) > 1 and claim_date is not None:
        window_matches = [s for s in pool if s.in_window(claim_date)]
        if window_matches:
            pool = window_matches
        else:
            deadline_matches = [
                s for s in pool if s.claim_deadline is None or claim_date <= s.claim_deadline
            ]
            if deadline_matches:
                pool = deadline_matches

    if len(pool) == 1:
        return SchemeResolution(Outcome.MATCH, pool[0], (pool[0],), f"resolved to {pool[0].id}")

    ids = ", ".join(s.id for s in pool)
    return SchemeResolution(
        Outcome.AMBIGUOUS,
        None,
        tuple(pool),
        f"multiple schemes match {norm_sku}: {ids}",
    )
