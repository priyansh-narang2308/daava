"""Write Daava's fictional fixture data (DAAVA-016/017/018) from DEMO_CASES_SPEC.md.

Deterministic: running it twice gives byte-identical files (tests check this).
Everything is fictional: brand, distributor, retailers, phones, GSTINs
(checksum-valid fakes built with kit.india.gstin_check_char).

    cd apps/daava && uv run python scripts/make_fixtures.py
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parents[1]), str(ROOT.parents[1] / "starter_kit")]
from kit.india import gstin_check_char  # noqa: E402

DATA = ROOT / "data"

# Family names say WHICH PRODUCT but not WHICH PACK, so every pack in the family
# carries them. An exact hit on one is therefore ambiguous until something else
# (a size word, bge-m3 on the size phrase, the ledger) decides. Until 2026-12-01
# these sat on the small pack only; holdout-2 showed that sent "the larger Masala
# Munch pack" to 150 g (docs/evals/MATCHING_ABLATION.md §3).
FAMILY = {
    "choco wafer": ["choco wafer", "chocolate wafer", "चॉको वेफर"],
    "masala munch": ["masala munch", "namkeen", "मसाला मंच नमकीन"],
}

SKUS = [
    # code, name, pack, aliases
    ("KF-CB-200", "Crunchy Bites Biscuit 200 g", 24,
     ["crunchy bites bada pack", "bade wale crunchy", "crunchy bites 200g", "क्रंची बाइट्स बड़ा पैक"]),
    ("KF-CB-075", "Crunchy Bites Biscuit 75 g", 48,
     ["crunchy bites chhota pack", "chhote wale crunchy", "crunchy bites 75g", "क्रंची बाइट्स छोटा पैक"]),
    ("KF-CW-060", "Choco Crème Wafer 60 g", 36, [*FAMILY["choco wafer"]]),
    ("KF-CW-120", "Choco Crème Wafer 120 g", 24, [*FAMILY["choco wafer"], "choco wafer family pack", "bada choco wafer"]),
    ("KF-MM-150", "Masala Munch Namkeen 150 g", 30, [*FAMILY["masala munch"]]),
    ("KF-MM-400", "Masala Munch Namkeen 400 g", 12, [*FAMILY["masala munch"], "masala munch bada", "namkeen family pack"]),
]

PARTIES = [
    # id, name, pan-like body for the fake GSTIN, phone, aliases
    ("R-01", "Sharma Kirana Store", "AAAPS1201K", "919800000101", ["sharma kirana", "sharma ji ki dukaan"]),
    ("R-02", "Gupta General Store", "AAAPG1202K", "919800000102", ["gupta ji ki dukaan", "गुप्ता जी की दुकान", "gupta general"]),
    ("R-03", "Verma Provision Store", "AAAPV1203K", "919800000103", ["verma ji", "verma provision"]),
    ("R-04", "Agarwal Traders", "AAAPA1204K", "919800000104", ["agarwal traders", "agarwal ji"]),
    ("R-05", "Jain Super Bazaar", "AAAPJ1205K", "919800000105", ["jain super bazaar", "jain bazaar"]),
]

PRICE = {"KF-CB-200": 480, "KF-CB-075": 432, "KF-CW-060": 396, "KF-CW-120": 456, "KF-MM-150": 450, "KF-MM-400": 420}

# invoice no, line, date, party, sku, cases
INVOICES = [
    ("NTL/26-27/1142", 1, "2026-11-12", "R-01", "KF-CB-200", 60),   # case 1
    ("NTL/26-27/1142", 2, "2026-11-12", "R-01", "KF-MM-150", 30),   # trap: SKU not in scheme
    ("NTL/26-27/1167", 1, "2026-11-16", "R-02", "KF-CB-200", 35),   # case 2
    ("NTL/26-27/1171", 1, "2026-11-17", "R-03", "KF-CB-200", 40),   # case 3 candidate A
    ("NTL/26-27/1172", 1, "2026-11-17", "R-03", "KF-CB-075", 40),   # case 3 candidate B
    ("NTL/26-27/1185", 1, "2026-11-20", "R-04", "KF-CB-200", 30),   # trap: already credited (CN-0007)
    ("NTL/26-27/1290", 1, "2026-12-01", "R-04", "KF-CB-075", 50),   # case 4: after the window
    ("NTL/26-27/1098", 1, "2026-10-30", "R-02", "KF-CW-060", 25),   # trap: before the window
] + [(f"NTL/26-27/{1200 + i}", 1, f"2026-11-{day:02d}", "R-05", "KF-CB-200", 150)
     for i, day in enumerate([3, 5, 7, 9, 11, 13, 15, 18, 20, 22, 25, 28], start=1)]  # case 5: 12 × 150

CREDIT_NOTES = [
    # ref, date, party, sku, cases, amount, settles
    ("CN-0007", "2026-11-28", "R-04", "KF-CB-200", 30, 450, "NTL/26-27/1185#1"),
]

CIRCULAR = """KURKURI FOODS PVT. LTD. (fictional)
Trade Scheme Circular No. SCH-KF-2026-11
Kurkuri Winter Volume Scheme

To: All appointed distributors, Madhya Pradesh

1. Validity: 01 Nov 2026 to 30 Nov 2026, both days inclusive, by invoice date.
2. Applicable to general trade retailers in Madhya Pradesh.
3. Eligible SKUs: KF-CB-200, KF-CB-075, KF-CW-060.
4. Payout per retailer per SKU on cases invoiced in the validity period:
   20-49 cases: Rs 15 per case
   50-99 cases: Rs 20 per case
   100 cases and above: Rs 25 per case
   Below 20 cases: no payout.
5. All cases are paid at the rate of the slab reached.
6. Claims must be supported by distributor invoices to the retailer.
"""

SCHEME_TRUTH = {
    "id": "SCH-KF-2026-11", "brand": "Kurkuri Foods", "title": "Kurkuri Winter Volume Scheme",
    "valid_from": "2026-11-01", "valid_to": "2026-11-30",
    "regions": ["Madhya Pradesh"], "retailer_classes": ["general trade"],
    "eligible_skus": ["KF-CB-200", "KF-CB-075", "KF-CW-060"],
    "slabs": [{"min_qty": 20, "max_qty": 49, "payout_per_unit": "15"},
              {"min_qty": 50, "max_qty": 99, "payout_per_unit": "20"},
              {"min_qty": 100, "max_qty": None, "payout_per_unit": "25"}],
    "payout_basis": "flat",
    # quotes that must appear verbatim in the circular text (evidence)
    "evidence_quotes": {
        "valid_from": "Validity: 01 Nov 2026", "valid_to": "to 30 Nov 2026, both days inclusive",
        "regions": "retailers in Madhya Pradesh", "retailer_classes": "general trade retailers",
        "eligible_skus": "Eligible SKUs: KF-CB-200, KF-CB-075, KF-CW-060.",
        "slabs": ["20-49 cases: Rs 15 per case", "50-99 cases: Rs 20 per case",
                  "100 cases and above: Rs 25 per case"],
        "payout_basis": "All cases are paid at the rate of the slab reached.",
    },
}


def gstin(body10: str) -> str:
    first14 = "23" + body10 + "1Z"
    return first14 + gstin_check_char(first14)


def pdf_bytes(lines: list[str]) -> bytes:
    """A minimal one-page PDF with Helvetica text (no external library)."""
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = "BT /F1 11 Tf 50 790 Td 14 TL\n" + "".join(f"({esc(l)}) Tj T*\n" for l in lines) + "ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content.encode('latin-1'))} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.4\n")
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1"))
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def _csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def build(out: Path = DATA) -> list[Path]:
    written = []
    p = out / "catalogs" / "skus.csv"
    _csv(p, ["code", "name", "brand", "pack_size", "aliases"],
         [[c, n, "Kurkuri Foods", pk, "|".join(a)] for c, n, pk, a in SKUS])
    written.append(p)
    p = out / "catalogs" / "parties.csv"
    _csv(p, ["id", "name", "region", "retailer_class", "city", "gstin", "phone", "aliases"],
         [[i, n, "Madhya Pradesh", "general trade", "Indore", gstin(b), ph, "|".join(a)] for i, n, b, ph, a in PARTIES])
    written.append(p)
    rows = [["invoice", inv, ln, d, party, sku, qty, PRICE[sku] * qty, "", ""] for inv, ln, d, party, sku, qty in INVOICES]
    rows += [["credit_note", ref, 1, d, party, sku, qty, amt, settles, "SCH-KF-2026-11"]
             for ref, d, party, sku, qty, amt, settles in CREDIT_NOTES]
    p = out / "ledgers" / "ledger_2026-11.csv"
    _csv(p, ["kind", "ref", "line_no", "date", "party_id", "sku_code", "qty_cases", "amount", "settles", "scheme_id"], rows)
    written.append(p)
    circ = out / "circulars"
    circ.mkdir(parents=True, exist_ok=True)
    (circ / "SCH-KF-2026-11.txt").write_text(CIRCULAR, encoding="utf-8")
    (circ / "SCH-KF-2026-11.pdf").write_bytes(pdf_bytes(CIRCULAR.splitlines()))
    (circ / "SCH-KF-2026-11.truth.json").write_text(json.dumps(SCHEME_TRUTH, indent=2, ensure_ascii=False) + "\n",
                                                    encoding="utf-8")
    written += [circ / "SCH-KF-2026-11.txt", circ / "SCH-KF-2026-11.pdf", circ / "SCH-KF-2026-11.truth.json"]
    inv = out / "invoices" / "NTL-26-27-1290.pdf"
    inv.parent.mkdir(parents=True, exist_ok=True)
    inv.write_bytes(pdf_bytes([
        "NARMADA TRADE LINKS (fictional), Indore", "TAX INVOICE", "Invoice No: NTL/26-27/1290",
        "Invoice Date: 01-12-2026", "Bill To: Agarwal Traders, Indore",
        "1. KF-CB-075 Crunchy Bites Biscuit 75 g    50 cases    Rs 432.00    Rs 21,600.00",
    ]))
    written.append(inv)
    return written


if __name__ == "__main__":
    for path in build():
        print(path.relative_to(ROOT))
