"""Load the distributor's data (catalogue, parties, ledger, scheme) into typed models.

Minimal DAAVA-016/017/018/043 for the vertical slice. The scheme's fields come
from a hand-checked truth file; every field's evidence quote is located in the
text extracted from the circular PDF, so a wrong quote fails loudly.
Automated circular extraction is DAAVA-044.
"""
from __future__ import annotations

import os

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from ..models.erp import InvoiceLine, LedgerEntry, LedgerKind, Party, Sku
from ..models.evidence import EvidenceRef
from ..models.scheme import Scheme
from .ledger_csv import parse_ledger_csv
from .pdf import pdf_pages


def _rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _split(v: str) -> list[str]:
    return [a for a in (v or "").split("|") if a.strip()]


@dataclass
class World:
    skus: dict[str, Sku]
    parties: dict[str, Party]
    invoice_lines: list[InvoiceLine]
    ledger: list[LedgerEntry]
    schemes: dict[str, Scheme]
    documents: dict[str, str] = field(default_factory=dict)   # doc_id -> text (for evidence checks)
    line_evidence: dict[str, EvidenceRef] = field(default_factory=dict)  # InvoiceLine.key -> ledger row

    def party_by_phone(self, phone: str | None) -> Party | None:
        hit = next((p for p in self.parties.values() if phone and p.phone == phone), None)
        if hit is None and phone:
            alias = test_phone_aliases().get(phone)
            hit = self.parties.get(alias) if alias else None
        return hit

    def lines_for(self, party_id: str, sku_code: str | None = None) -> list[InvoiceLine]:
        return [ln for ln in self.invoice_lines
                if ln.party_id == party_id and (sku_code is None or ln.sku_code == sku_code)]

    def credited_keys(self) -> set[str]:
        return {k for e in self.ledger if e.kind is LedgerKind.CREDIT_NOTE for k in e.settles}


def load_scheme(pdf_path: Path, truth_path: Path) -> tuple[Scheme, str, str]:
    text = "\n".join(pdf_pages(pdf_path.read_bytes()))
    truth = json.loads(truth_path.read_text(encoding="utf-8"))
    quotes = truth.pop("evidence_quotes")
    doc_id = f"circular:{pdf_path.name}"
    evidence = {f: tuple(EvidenceRef.from_text(doc_id, text, x, page=1) for x in ([q] if isinstance(q, str) else q))
                for f, q in quotes.items()}
    return Scheme(**truth, field_evidence=evidence), doc_id, text


def load_world(data_dir: Path) -> World:
    cat = data_dir / "catalogs"
    skus = {r["code"]: Sku(code=r["code"], name=r["name"], brand=r["brand"], pack_size=int(r["pack_size"]),
                           aliases=_split(r["aliases"])) for r in _rows(cat / "skus.csv")}
    parties = {r["id"]: Party(id=r["id"], name=r["name"], region=r["region"], retailer_class=r["retailer_class"],
                              city=r["city"], gstin=r["gstin"] or None, phone=r["phone"] or None,
                              aliases=_split(r["aliases"])) for r in _rows(cat / "parties.csv")}
    lines, ledger, line_ev, docs = [], [], {}, {}
    for path in sorted((data_dir / "ledgers").glob("*.csv")):
        text = path.read_text(encoding="utf-8")
        doc_id = f"ledger:{path.name}"
        docs[doc_id] = text
        parsed = parse_ledger_csv(text, doc_id=doc_id, strict=True)
        lines.extend(parsed.invoice_lines)
        ledger.extend(parsed.entries)
        line_ev.update(parsed.line_evidence)
    schemes = {}
    for truth in sorted((data_dir / "circulars").glob("*.truth.json")):
        scheme, doc_id, text = load_scheme(truth.with_name(truth.name.replace(".truth.json", ".pdf")), truth)
        schemes[scheme.id], docs[doc_id] = scheme, text
    return World(skus, parties, lines, ledger, schemes, docs, line_ev)


def test_phone_aliases() -> dict[str, str]:
    """Live sandbox testing only: DAAVA_TEST_PHONE_ALIASES="919800000000=R-01,..." in the git-ignored .env
    lets a consenting tester's real WhatsApp number stand in for a fictional shop. Real numbers never go in data/."""
    raw = os.environ.get("DAAVA_TEST_PHONE_ALIASES", "")
    pairs = (item.split("=", 1) for item in raw.split(",") if "=" in item)
    return {ph.strip().lstrip("+"): pid.strip() for ph, pid in pairs}

