"""Tests for deterministic scheme circular resolution and tie abstention (DAAVA-049)."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.matching.matcher import Outcome
from apps.daava.backend.matching.scheme import resolve_scheme
from apps.daava.backend.models.erp import InvoiceLine
from apps.daava.backend.models.scheme import Scheme, Slab

DATA = Path(__file__).resolve().parents[2] / "data"


def _clone_scheme(base: Scheme, *, scheme_id: str, valid_from: dt.date, valid_to: dt.date, skus=None) -> Scheme:
    return base.model_copy(
        update={
            "id": scheme_id,
            "valid_from": valid_from,
            "valid_to": valid_to,
            "claim_deadline": None,
            "eligible_skus": skus or base.eligible_skus,
            "slabs": (Slab(min_qty=10, max_qty=None, payout_per_unit="10"),),
        }
    )


def test_resolve_scheme_filters_by_sku_and_date_window():
    world = load_world(DATA)
    nov = world.schemes["SCH-KF-2026-11"]
    dec = _clone_scheme(nov, scheme_id="SCH-KF-2026-12", valid_from=dt.date(2026, 12, 1), valid_to=dt.date(2026, 12, 31))
    party = world.parties["R-01"]

    res_nov = resolve_scheme(
        [nov, dec],
        sku_code="KF-CB-200",
        party=party,
        invoice_lines=[InvoiceLine(invoice_no="NTL/26-27/1142", line_no=1, invoice_date=dt.date(2026, 11, 12),
                                   party_id="R-01", sku_code="KF-CB-200", qty=60, unit_price="480")],
    )
    assert res_nov.outcome is Outcome.MATCH
    assert res_nov.scheme is nov

    res_dec = resolve_scheme(
        [nov, dec],
        sku_code="KF-CB-200",
        party=party,
        claim_date=dt.date(2026, 12, 5),
    )
    assert res_dec.outcome is Outcome.MATCH
    assert res_dec.scheme is dec


def test_resolve_scheme_abstains_on_overlapping_tie():
    world = load_world(DATA)
    s1 = world.schemes["SCH-KF-2026-11"]
    s2 = _clone_scheme(s1, scheme_id="SCH-KF-2026-11-BONUS", valid_from=s1.valid_from, valid_to=s1.valid_to)
    party = world.parties["R-01"]

    res = resolve_scheme([s1, s2], sku_code="KF-CB-200", party=party, claim_date=dt.date(2026, 11, 15))
    assert res.outcome is Outcome.AMBIGUOUS
    assert res.scheme is None
    assert {s.id for s in res.candidates} == {"SCH-KF-2026-11", "SCH-KF-2026-11-BONUS"}


def test_resolve_scheme_all_five_demo_cases_resolve_to_november_scheme():
    world = load_world(DATA)
    for party_id, sku in (("R-01", "KF-CB-200"), ("R-02", "KF-CB-200"), ("R-03", "KF-CB-200"),
                          ("R-04", "KF-CB-075"), ("R-05", "KF-CB-200")):
        res = resolve_scheme(
            world.schemes.values(),
            sku_code=sku,
            party=world.parties[party_id],
            invoice_lines=world.lines_for(party_id, sku),
            claim_date=dt.date(2026, 12, 2),
        )
        assert res.outcome is Outcome.MATCH
        assert res.scheme is not None
        assert res.scheme.id == "SCH-KF-2026-11"
