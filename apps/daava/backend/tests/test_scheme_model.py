"""DAAVA-010: scheme circular model and evidence references."""
import datetime as dt

import pytest
from pydantic import ValidationError

from apps.daava.backend.models.evidence import EvidenceRef, Provenance, Source, sha256_hex
from apps.daava.backend.models.money import Money
from apps.daava.backend.models.scheme import PayoutBasis, Scheme

from .conftest import CIRCULAR_TEXT, circular_ref, scheme_kwargs


def test_demo_scheme_loads(demo_scheme):
    s = demo_scheme
    assert s.payout_basis is PayoutBasis.FLAT and s.regions == {"madhya pradesh"}
    assert s.eligible_skus == {"KF-CB-200", "KF-CB-075", "KF-CW-060"} and "KF-MM-150" not in s.eligible_skus
    assert s.slabs[1].payout_per_unit == Money("20")


@pytest.mark.parametrize("qty,rate", [(19, None), (20, "15"), (49, "15"), (50, "20"), (99, "20"), (100, "25"), (1800, "25")])
def test_slab_lookup_boundaries(demo_scheme, qty, rate):
    slab = demo_scheme.slab_for(qty)
    assert (slab.payout_per_unit if slab else None) == (Money(rate) if rate else None)


@pytest.mark.parametrize("day,inside", [("2026-10-31", False), ("2026-11-01", True), ("2026-11-30", True), ("2026-12-01", False)])
def test_window_inclusive(demo_scheme, day, inside):
    assert demo_scheme.in_window(dt.date.fromisoformat(day)) is inside


@pytest.mark.parametrize("overrides,msg", [
    ({"valid_from": "2026-12-01", "valid_to": "2026-11-01"}, "after valid_to"),
    ({"slabs": [{"min_qty": 20, "max_qty": 60, "payout_per_unit": "15"},
                {"min_qty": 50, "max_qty": 99, "payout_per_unit": "20"}]}, "overlap"),
    ({"slabs": [{"min_qty": 50, "max_qty": 99, "payout_per_unit": "20"},
                {"min_qty": 20, "max_qty": 49, "payout_per_unit": "15"}]}, "overlap or are unsorted"),
    ({"slabs": [{"min_qty": 20, "max_qty": None, "payout_per_unit": "15"},
                {"min_qty": 50, "max_qty": 99, "payout_per_unit": "20"}]}, "open-ended"),
    ({"slabs": [{"min_qty": 50, "max_qty": 20, "payout_per_unit": "15"}]}, "below min"),
    ({"slabs": [{"min_qty": 20, "max_qty": 49, "payout_per_unit": "0"}]}, "positive"),
    ({"slabs": [{"min_qty": 20, "max_qty": 49, "payout_per_unit": 15.0}]}, "float"),
    ({"slabs": []}, "at least 1"),
    ({"eligible_skus": []}, "at least 1"),
    ({"claim_deadline": "2026-11-15"}, "claim_deadline"),
    ({"tax_treatment": "GST extra as applicable"}, "tax_treatment"),
])
def test_invalid_circulars_rejected(overrides, msg):
    with pytest.raises(ValidationError, match=msg):
        Scheme(**scheme_kwargs(**overrides))


def test_every_rule_field_needs_evidence():
    kw = scheme_kwargs()
    del kw["field_evidence"]["slabs"]
    with pytest.raises(ValidationError, match="no evidence for: slabs"):
        Scheme(**kw)


def test_scheme_is_frozen_and_round_trips(demo_scheme):
    with pytest.raises(ValidationError):
        demo_scheme.valid_to = dt.date(2026, 12, 31)
    assert Scheme.model_validate_json(demo_scheme.model_dump_json()) == demo_scheme


def test_evidence_ref_locates_quote_and_detects_tampering():
    ref = circular_ref("to 30 Nov 2026")
    assert CIRCULAR_TEXT[ref.char_start:ref.char_end] == "to 30 Nov 2026"
    assert ref.matches(CIRCULAR_TEXT)
    assert not ref.matches(CIRCULAR_TEXT.replace("30 Nov", "31 Dec"))
    with pytest.raises(ValueError, match="not found"):
        circular_ref("31 Dec 2026")


def test_evidence_span_must_match_quote():
    with pytest.raises(ValidationError, match="quote length"):
        EvidenceRef(doc_id="d", sha256=sha256_hex("x"), quote="abc", char_start=0, char_end=5)
    with pytest.raises(ValidationError):
        EvidenceRef(doc_id="d", sha256="not-a-hash", quote="abc")


def test_sie_provenance_records_model_and_backend():
    p = Provenance(source=Source.SIE_MODEL, model="urchade/gliner_multi_pii-v1", served_by="local", score=0.91)
    ref = EvidenceRef.from_text("msg:1", "Sharma Kirana se", "Sharma Kirana", provenance=p)
    assert ref.provenance.served_by == "local"
    with pytest.raises(ValidationError, match="served_by"):
        Provenance(source=Source.SIE_MODEL, model="BAAI/bge-m3")
    with pytest.raises(ValidationError, match="actor_id"):
        Provenance(source=Source.HUMAN)
