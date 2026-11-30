"""DAAVA-011: ERP catalogue, parties, invoice lines and ledger (fictional data)."""
import pytest
from pydantic import ValidationError

from kit.india import gstin_check_char

from apps.daava.backend.models.erp import (InvoiceLine, LedgerEntry, LedgerKind, Party, Sku,
                                           normalise_alias, normalise_invoice_no)
from apps.daava.backend.models.money import Money, Quantity

FIRST14 = "23AAAPK" + "1234" + "K1Z"   # fictional MP-registered GSTIN body
GOOD_GSTIN = FIRST14 + gstin_check_char(FIRST14)
BAD_GSTIN = FIRST14 + ("0" if gstin_check_char(FIRST14) != "0" else "1")


def test_sku_aliases_normalised_and_deduplicated():
    sku = Sku(code="kf-cb-200", name="Crunchy Bites 200 g", brand="Kurkuri Foods", pack_size=24,
              aliases=["Crunchy Bites bada pack", "crunchy  bites BADA pack", "क्रंची बाइट्स", "", "CB 200"])
    assert sku.code == "KF-CB-200"
    assert sku.aliases == ("crunchy bites bada pack", "क्रंची बाइट्स", "cb 200")
    assert sku.search_texts[0] == "crunchy bites 200 g"


def test_alias_nfc_normalisation():
    decomposed = "क़"            # क + nukta (two code points)
    composed = "क़"           # क़ precomposed
    assert normalise_alias(decomposed) == normalise_alias(composed)


def test_party_gstin_checksum():
    p = Party(id="R-01", name="Sharma Kirana", region="Madhya Pradesh", retailer_class="General Trade",
              gstin=GOOD_GSTIN.lower(), phone="+91 98000 00001", aliases=["Sharma ji", "sharma ji"])
    assert p.gstin == GOOD_GSTIN and p.region == "madhya pradesh" and p.phone == "919800000001"
    assert p.aliases == ("sharma ji",)
    with pytest.raises(ValidationError, match="checksum"):
        Party(id="R-02", name="Gupta General Store", region="MP", retailer_class="gt", gstin=BAD_GSTIN)
    assert Party(id="R-03", name="Verma", region="MP", retailer_class="gt", gstin="").gstin is None


@pytest.mark.parametrize("raw", ["NTL/26-27/1142", "ntl / 26-27 / 1142", "NTL_26_27_1142", " ntl-26/27-1142 "])
def test_invoice_number_normalisation(raw):
    assert normalise_invoice_no(raw) == "NTL/26/27/1142"


def test_invoice_line():
    line = InvoiceLine(invoice_no="ntl / 26-27 / 1142", line_no=1, invoice_date="2026-11-12",
                       party_id="R-01", sku_code="kf-cb-200", qty="60 peti", unit_price="480")
    assert line.key == "NTL/26/27/1142#1" and line.qty == Quantity(60) and line.sku_code == "KF-CB-200"
    with pytest.raises(ValidationError):
        InvoiceLine(invoice_no="X", line_no=1, invoice_date="2026-11-12", party_id="R-01",
                    sku_code="KF-CB-200", qty="2.5")
    with pytest.raises(ValidationError):
        InvoiceLine(invoice_no="X", line_no=1, invoice_date="2026-11-12", party_id="R-01",
                    sku_code="KF-CB-200", qty=10, unit_price=480.0)


def test_credit_note_settles_invoice_lines():
    cn = LedgerEntry(ref="CN-0007", kind="credit_note", date="2026-11-25", party_id="R-01",
                     amount="300", scheme_id="SCH-KF-2026-11", sku_code="kf-cb-200", qty=20,
                     settles=["ntl/26-27/1142#1", "NTL/26/27/1142#1"])
    assert cn.kind is LedgerKind.CREDIT_NOTE and cn.settles == ("NTL/26/27/1142#1",)
    assert cn.amount == Money("300")


@pytest.mark.parametrize("kw,msg", [
    ({"kind": "invoice", "settles": ["A#1"]}, "only credit notes"),
    ({"kind": "credit_note", "settles": ["no-line-number"]}, "INVOICE#LINE"),
    ({"kind": "credit_note", "amount": "-300"}, "positive"),
    ({"kind": "credit_note", "qty": "20 pcs"}, "cases"),
])
def test_invalid_ledger_entries(kw, msg):
    base = dict(ref="CN-1", date="2026-11-25", party_id="R-01", amount="300")
    with pytest.raises(ValidationError, match=msg):
        LedgerEntry(**{**base, **kw})
