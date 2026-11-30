"""Shared fictional fixtures (Kurkuri Foods world from DEMO_CASES_SPEC.md)."""
import pytest

from apps.daava.backend.models.evidence import EvidenceRef
from apps.daava.backend.models.scheme import Scheme

# A short fictional circular; DAAVA-017 builds the real PDF fixture.
CIRCULAR_TEXT = (
    "Kurkuri Foods - Kurkuri Winter Volume Scheme (SCH-KF-2026-11)\n"
    "Validity: 01 Nov 2026 to 30 Nov 2026 (by invoice date).\n"
    "Applicable to general trade retailers in Madhya Pradesh.\n"
    "Eligible SKUs: KF-CB-200, KF-CB-075, KF-CW-060.\n"
    "Slabs per retailer per SKU: 20-49 cases Rs 15/case; 50-99 cases Rs 20/case; 100+ cases Rs 25/case.\n"
    "All cases are paid at the rate of the slab reached.\n"
)


def circular_ref(quote: str) -> EvidenceRef:
    return EvidenceRef.from_text("circular:SCH-KF-2026-11", CIRCULAR_TEXT, quote, page=1)


def scheme_kwargs(**overrides) -> dict:
    ev = {
        "valid_from": (circular_ref("Validity: 01 Nov 2026"),),
        "valid_to": (circular_ref("to 30 Nov 2026"),),
        "regions": (circular_ref("Madhya Pradesh"),),
        "retailer_classes": (circular_ref("general trade retailers"),),
        "eligible_skus": (circular_ref("Eligible SKUs: KF-CB-200, KF-CB-075, KF-CW-060."),),
        "slabs": (circular_ref("20-49 cases Rs 15/case; 50-99 cases Rs 20/case; 100+ cases Rs 25/case."),),
        "payout_basis": (circular_ref("All cases are paid at the rate of the slab reached."),),
    }
    data = dict(
        id="SCH-KF-2026-11", brand="Kurkuri Foods", title="Kurkuri Winter Volume Scheme",
        valid_from="2026-11-01", valid_to="2026-11-30",
        regions=["Madhya Pradesh"], retailer_classes=["general trade"],
        eligible_skus=["KF-CB-200", "KF-CB-075", "KF-CW-060"],
        slabs=[{"min_qty": 20, "max_qty": 49, "payout_per_unit": "15"},
               {"min_qty": 50, "max_qty": 99, "payout_per_unit": "20"},
               {"min_qty": 100, "max_qty": None, "payout_per_unit": "25"}],
        payout_basis="flat", field_evidence=ev,
    )
    data.update(overrides)
    return data


@pytest.fixture
def demo_scheme() -> Scheme:
    return Scheme(**scheme_kwargs())
