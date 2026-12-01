"""ERP master data and ledger history (DAAVA-011).

Catalogue (`Sku`), parties (`Party`), invoice lines and ledger entries,
including past credit notes that settle scheme claims. Aliases are what the
matchers (DAAVA-047/048: BM25 + SIE bge-m3 + reranker) search; they are
normalised here once so every index sees the same strings.
"""
from __future__ import annotations

import datetime as dt
import re
import unicodedata
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from kit.india import is_gstin

from .money import Money, Quantity, Unit

_SEP = re.compile(r"[/\-_]+")


def normalise_alias(text: str) -> str:
    """NFC, lower-case, fold Latin diacritics; Devanagari is kept as written."""
    folded = []
    for ch in unicodedata.normalize("NFC", text).lower():
        if "\u00c0" <= ch <= "\u024f":
            folded.append(unicodedata.normalize("NFKD", ch)[0])
        else:
            folded.append(ch)
    return " ".join(unicodedata.normalize("NFC", "".join(folded)).split())


def normalise_aliases(values) -> tuple[str, ...]:
    seen: dict[str, None] = {}
    for v in values or ():
        a = normalise_alias(str(v))
        if a:
            seen.setdefault(a, None)
    return tuple(seen)


def normalise_invoice_no(text: str) -> str:
    """RULES_SPEC §0: strip whitespace, upper-case, unify '/', '-', '_' to '/'.

    'ntl / 26-27 / 1142' -> 'NTL/26/27/1142'
    """
    t = "".join(unicodedata.normalize("NFKC", text).split()).upper()
    return _SEP.sub("/", t).strip("/")


class Sku(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    code: str = Field(min_length=1)
    name: str = Field(min_length=1)
    brand: str = Field(min_length=1)
    pack_size: int = Field(gt=0, description="pieces per case")
    aliases: tuple[str, ...] = ()

    @field_validator("code")
    @classmethod
    def _code(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("aliases", mode="before")
    @classmethod
    def _aliases(cls, v):
        return normalise_aliases(v)

    @property
    def search_texts(self) -> tuple[str, ...]:
        """Name plus aliases, normalised and deduplicated, for the catalogue index."""
        return normalise_aliases((self.name, *self.aliases))


class Party(BaseModel):
    """A retailer (or other counterparty) in the distributor's books. Fictional data only."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    region: str = Field(min_length=1)
    retailer_class: str = Field(min_length=1)
    city: str = ""
    gstin: str | None = None
    phone: str | None = None   # WhatsApp number as Kapso sends it (digits, country code)
    aliases: tuple[str, ...] = ()

    @field_validator("region", "retailer_class")
    @classmethod
    def _lower(cls, v: str) -> str:
        return normalise_alias(v)

    @field_validator("gstin")
    @classmethod
    def _gstin(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        v = v.strip().upper()
        if not is_gstin(v):
            raise ValueError("GSTIN fails format or checksum")
        return v

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str | None) -> str | None:
        if not v:
            return None
        digits = re.sub(r"\D", "", v)
        if not 10 <= len(digits) <= 15:
            raise ValueError("phone must have 10-15 digits")
        return digits

    @field_validator("aliases", mode="before")
    @classmethod
    def _aliases(cls, v):
        return normalise_aliases(v)

    @property
    def search_texts(self) -> tuple[str, ...]:
        return normalise_aliases((self.name, *self.aliases))


class InvoiceLine(BaseModel):
    """One SKU line of a sales invoice from the distributor to a retailer."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    invoice_no: str
    line_no: int = Field(ge=1)
    invoice_date: dt.date
    party_id: str = Field(min_length=1)
    sku_code: str = Field(min_length=1)
    qty: Quantity
    unit_price: Money | None = None

    @field_validator("invoice_no")
    @classmethod
    def _inv(cls, v: str) -> str:
        n = normalise_invoice_no(v)
        if not n:
            raise ValueError("empty invoice number")
        return n

    @field_validator("sku_code")
    @classmethod
    def _sku(cls, v: str) -> str:
        return v.strip().upper()

    @property
    def key(self) -> str:
        """Stable reference used by R-103 duplicate checks and evidence."""
        return f"{self.invoice_no}#{self.line_no}"


class LedgerKind(str, Enum):
    INVOICE = "invoice"
    CREDIT_NOTE = "credit_note"   # e.g. a scheme payout already credited to the retailer
    PAYMENT = "payment"


class LedgerEntry(BaseModel):
    """A row of the party ledger. Credit notes may settle specific invoice lines (R-103, R-105)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    ref: str = Field(min_length=1)
    kind: LedgerKind
    date: dt.date
    party_id: str = Field(min_length=1)
    amount: Money
    scheme_id: str | None = None
    sku_code: str | None = None
    qty: Quantity | None = None
    settles: tuple[str, ...] = ()   # InvoiceLine.key values this entry settles
    note: str = ""

    @field_validator("settles", mode="before")
    @classmethod
    def _settles(cls, v):
        out = []
        for key in v or ():
            inv, _, line = str(key).rpartition("#")
            if not inv or not line.isdigit():
                raise ValueError(f"settles entry {key!r} must look like INVOICE#LINE")
            out.append(f"{normalise_invoice_no(inv)}#{int(line)}")
        return tuple(dict.fromkeys(out))

    @field_validator("sku_code")
    @classmethod
    def _sku(cls, v: str | None) -> str | None:
        return v.strip().upper() if v else None

    @model_validator(mode="after")
    def _check(self) -> LedgerEntry:
        if self.amount <= 0:
            raise ValueError("ledger amount must be positive; kind gives the direction")
        if self.kind is LedgerKind.CREDIT_NOTE and self.qty is not None and self.qty.unit is not Unit.CASE:
            raise ValueError("credit-note quantities are in cases")
        if self.settles and self.kind is not LedgerKind.CREDIT_NOTE:
            raise ValueError("only credit notes settle invoice lines")
        return self
