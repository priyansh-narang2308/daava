"""Tests for ERP ledger CSV ingestion and row-level error reporting (DAAVA-043)."""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from apps.daava.backend.api.app import build_app
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.ledger_csv import LedgerCsvError, parse_ledger_csv
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.sie.client import FakeSIE

DATA = Path(__file__).resolve().parents[2] / "data"


def test_parse_ledger_csv_imports_fixture_cleanly():
    csv_path = next((DATA / "ledgers").glob("*.csv"))
    res = parse_ledger_csv(csv_path.read_text(encoding="utf-8"), doc_id=f"ledger:{csv_path.name}", strict=True)
    assert res.ok
    assert res.errors == ()
    assert len(res.invoice_lines) >= 10
    assert len(res.entries) > len(res.invoice_lines)
    first = res.invoice_lines[0]
    assert first.unit_price.amount == Decimal("480")
    assert res.line_evidence[first.key].matches(csv_path.read_text(encoding="utf-8"))


def test_corrupted_rows_report_exact_line_numbers_instead_of_dropping():
    raw = "\n".join([
        "kind,ref,line_no,date,party_id,sku_code,qty_cases,amount,settles,scheme_id",
        "invoice,NTL/26-27/2001,1,2026-11-12,R-01,KF-CB-200,10,4800,,",
        "invoice,NTL/26-27/2002,1,bad-date,R-01,KF-CB-200,10,4800,,",
        "invoice,NTL/26-27/2003,1,2026-11-12,R-01,KF-CB-200,0,4800,,",
        "invoice,NTL/26-27/2004,1,2026-11-12,R-01,KF-CB-200,5,not-money,,",
    ])
    res = parse_ledger_csv(raw, doc_id="ledger:bad.csv", strict=False)
    assert not res.ok
    assert len(res.invoice_lines) == 1
    assert [e.line for e in res.errors] == [3, 4, 5]

    with pytest.raises(LedgerCsvError, match="3 error"):
        parse_ledger_csv(raw, strict=True)


def test_missing_columns_and_post_ledger_import_endpoint():
    missing = parse_ledger_csv("kind,ref\ninvoice,A\n")
    assert not missing.ok
    assert missing.errors[0].line == 1
    assert "missing required columns" in missing.errors[0].reason

    app = build_app(Daava(load_world(DATA), FakeSIE()), "test-secret", env_name="development")
    client = TestClient(app)

    csv_path = next((DATA / "ledgers").glob("*.csv"))
    ok = client.post(f"/ledger/import?doc_id={csv_path.name}", content=csv_path.read_bytes())
    assert ok.status_code == 200
    assert ok.json()["ok"] is True
    assert ok.json()["imported_invoices"] >= 10

    bad = client.post("/ledger/import", content=b"kind,ref\ninvoice,A\n")
    assert bad.status_code == 422
    assert bad.json()["errors"][0]["line"] == 1
