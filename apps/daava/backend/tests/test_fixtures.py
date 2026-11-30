"""DAAVA-016/017/018: fictional fixtures are reproducible, load cleanly and match DEMO_CASES_SPEC."""
import datetime as dt
import importlib.util
import sys
from pathlib import Path

import pytest

from apps.daava.backend.ingestion.pdf import find_invoice_numbers, pdf_pages
from apps.daava.backend.ingestion.world import load_world

APP = Path(__file__).resolve().parents[2]
DATA = APP / "data"
_spec = importlib.util.spec_from_file_location("make_fixtures", APP / "scripts" / "make_fixtures.py")
make_fixtures = importlib.util.module_from_spec(_spec)
sys.modules["make_fixtures"] = make_fixtures
_spec.loader.exec_module(make_fixtures)


@pytest.fixture(scope="module")
def world():
    return load_world(DATA)


def test_generator_is_deterministic_and_matches_committed(tmp_path):
    for path in make_fixtures.build(tmp_path):
        rel = path.relative_to(tmp_path)
        assert path.read_bytes() == (DATA / rel).read_bytes(), f"{rel} is stale: run scripts/make_fixtures.py"


def test_world_loads(world):
    assert {"KF-CB-200", "KF-CB-075", "KF-CW-060", "KF-MM-150"} <= set(world.skus)
    assert set(world.parties) == {"R-01", "R-02", "R-03", "R-04", "R-05"}
    assert all(p.gstin and p.phone for p in world.parties.values())
    assert "गुप्ता जी की दुकान" in world.parties["R-02"].aliases


def in_window_qty(world, party, sku):
    scheme = world.schemes["SCH-KF-2026-11"]
    credited = world.credited_keys()
    return sum(ln.qty.value for ln in world.lines_for(party, sku)
               if scheme.in_window(ln.invoice_date) and ln.key not in credited)


@pytest.mark.parametrize("party,sku,qty", [
    ("R-01", "KF-CB-200", 60), ("R-02", "KF-CB-200", 35), ("R-03", "KF-CB-200", 40),
    ("R-03", "KF-CB-075", 40), ("R-04", "KF-CB-075", 0), ("R-04", "KF-CB-200", 0), ("R-05", "KF-CB-200", 1800),
])
def test_demo_quantities_derive_from_ledger(world, party, sku, qty):
    assert in_window_qty(world, party, sku) == qty


def test_case4_invoice_after_window(world):
    (line,) = world.lines_for("R-04", "KF-CB-075")
    assert line.invoice_date == dt.date(2026, 12, 1) and line.qty.value == 50


def test_scheme_evidence_points_into_circular_pdf(world):
    scheme = world.schemes["SCH-KF-2026-11"]
    text = world.documents["circular:SCH-KF-2026-11.pdf"]
    assert all(ref.matches(text) for refs in scheme.field_evidence.values() for ref in refs)


def test_invoice_pdf_number_is_readable():
    text = "\n".join(pdf_pages((DATA / "invoices" / "NTL-26-27-1290.pdf").read_bytes()))
    assert find_invoice_numbers(text)[0][0] == "NTL/26/27/1290"
