"""ERP / sales ledger CSV ingestion with row-level error reporting (DAAVA-043).

Parses distributor invoice lines and credit notes using exact `Decimal` arithmetic.
Corrupted rows (bad dates, invalid numbers, negative/zero quantities, missing fields)
are collected with their 1-based file line number rather than silently dropped.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from decimal import Decimal

from pydantic import ValidationError

from ..models.erp import InvoiceLine, LedgerEntry, LedgerKind
from ..models.evidence import EvidenceRef
from ..models.money import Money

REQUIRED_COLUMNS = (
    "kind",
    "ref",
    "line_no",
    "date",
    "party_id",
    "sku_code",
    "qty_cases",
    "amount",
    "settles",
    "scheme_id",
)


@dataclass(frozen=True)
class CsvRowError:
    line: int
    reason: str
    raw: str = ""


@dataclass(frozen=True)
class LedgerImportResult:
    doc_id: str
    invoice_lines: tuple[InvoiceLine, ...]
    entries: tuple[LedgerEntry, ...]
    line_evidence: dict[str, EvidenceRef]
    errors: tuple[CsvRowError, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.errors


class LedgerCsvError(ValueError):
    def __init__(self, result: LedgerImportResult) -> None:
        self.result = result
        summary = "; ".join(f"line {e.line}: {e.reason}" for e in result.errors[:5])
        super().__init__(f"Ledger CSV has {len(result.errors)} error(s): {summary}")


def _split_pipes(val: str) -> list[str]:
    return [item.strip() for item in (val or "").split("|") if item.strip()]


def parse_ledger_csv(
    text: str,
    *,
    doc_id: str = "ledger:upload.csv",
    strict: bool = False,
) -> LedgerImportResult:
    """Parse ledger CSV text into typed `InvoiceLine` / `LedgerEntry` records and errors."""
    raw_lines = text.splitlines()
    if not raw_lines or not raw_lines[0].strip():
        res = LedgerImportResult(doc_id, (), (), {}, (CsvRowError(1, "empty CSV payload"),))
        if strict:
            raise LedgerCsvError(res)
        return res

    reader = csv.DictReader(io.StringIO(text))
    fieldnames = reader.fieldnames or []
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
    if missing_cols:
        err = CsvRowError(1, f"missing required columns: {', '.join(missing_cols)}", raw_lines[0])
        res = LedgerImportResult(doc_id, (), (), {}, (err,))
        if strict:
            raise LedgerCsvError(res)
        return res

    invoice_lines: list[InvoiceLine] = []
    entries: list[LedgerEntry] = []
    line_evidence: dict[str, EvidenceRef] = {}
    errors: list[CsvRowError] = []

    for file_line, row in enumerate(reader, start=2):
        raw_row = raw_lines[file_line - 1] if file_line - 1 < len(raw_lines) else ""
        if None in row:
            errors.append(CsvRowError(file_line, "extra unaligned CSV columns", raw_row))
            continue
        try:
            kind_raw = (row.get("kind") or "").strip()
            kind = LedgerKind(kind_raw)
            qty_str = (row.get("qty_cases") or "").strip()
            qty_val = int(qty_str) if qty_str else None
            amt = Money((row.get("amount") or "").strip())

            entry = LedgerEntry(
                ref=(row.get("ref") or "").strip(),
                kind=kind,
                date=(row.get("date") or "").strip(),
                party_id=(row.get("party_id") or "").strip(),
                amount=amt,
                sku_code=(row.get("sku_code") or "").strip() or None,
                qty=qty_val,
                settles=_split_pipes(row.get("settles") or ""),
                scheme_id=(row.get("scheme_id") or "").strip() or None,
            )

            if kind is LedgerKind.INVOICE:
                if qty_val is None or qty_val <= 0:
                    raise ValueError("invoice row requires positive whole qty_cases")
                line_no = int((row.get("line_no") or "").strip())
                unit_dec = amt.amount / Decimal(qty_val)
                inv_line = InvoiceLine(
                    invoice_no=entry.ref,
                    line_no=line_no,
                    invoice_date=entry.date,
                    party_id=entry.party_id,
                    sku_code=entry.sku_code or "",
                    qty=qty_val,
                    unit_price=unit_dec,
                )
                invoice_lines.append(inv_line)
                if raw_row and raw_row in text:
                    line_evidence[inv_line.key] = EvidenceRef.from_text(doc_id, text, raw_row)

            entries.append(entry)
        except (ValidationError, ValueError, KeyError) as exc:
            errors.append(CsvRowError(file_line, str(exc).splitlines()[0], raw_row))

    res = LedgerImportResult(
        doc_id=doc_id,
        invoice_lines=tuple(invoice_lines),
        entries=tuple(entries),
        line_evidence=line_evidence,
        errors=tuple(errors),
    )
    if strict and not res.ok:
        raise LedgerCsvError(res)
    return res
