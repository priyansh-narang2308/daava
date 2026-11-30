"""Trade-scheme circular model (DAAVA-010).

A `Scheme` is the typed form of a brand's scheme circular. Each rule-relevant
field must point to the clause it was read from (`field_evidence`), so every
decision in the dossier can quote the circular. Semantics follow RULES_SPEC.md.
"""
from __future__ import annotations

import datetime as dt
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .evidence import EvidenceRef
from .money import Money

# Fields a rule reads; each needs at least one evidence reference.
EVIDENCED_FIELDS = ("valid_from", "valid_to", "regions", "retailer_classes", "eligible_skus", "slabs", "payout_basis")


class PayoutBasis(str, Enum):
    FLAT = "flat"                # every case at the rate of the slab the total falls in
    INCREMENTAL = "incremental"  # each case at the rate of the slab it falls in


class SlabScope(str, Enum):
    RETAILER_SKU = "retailer_sku"  # slabs apply per retailer per SKU (default)
    RETAILER = "retailer"          # quantities pooled across the scheme's SKUs


class Slab(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    min_qty: int = Field(ge=1)
    max_qty: int | None = None      # None = open-ended top slab
    payout_per_unit: Money

    @model_validator(mode="after")
    def _check(self) -> Slab:
        if self.max_qty is not None and self.max_qty < self.min_qty:
            raise ValueError(f"slab max {self.max_qty} below min {self.min_qty}")
        if self.payout_per_unit <= 0:
            raise ValueError("payout per unit must be positive")
        return self

    def contains(self, qty: int) -> bool:
        return qty >= self.min_qty and (self.max_qty is None or qty <= self.max_qty)


class Scheme(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    brand: str = Field(min_length=1)
    title: str = ""
    valid_from: dt.date
    valid_to: dt.date
    claim_deadline: dt.date | None = None
    regions: frozenset[str] = Field(min_length=1)
    retailer_classes: frozenset[str] = Field(min_length=1)
    eligible_skus: frozenset[str] = Field(min_length=1)
    slabs: tuple[Slab, ...] = Field(min_length=1)
    payout_basis: PayoutBasis = PayoutBasis.FLAT
    slab_scope: SlabScope = SlabScope.RETAILER_SKU
    tax_treatment: str | None = None   # raw clause text if the circular mentions tax; None = not stated
    version: int = Field(default=1, ge=1)
    field_evidence: dict[str, tuple[EvidenceRef, ...]]

    @field_validator("regions", "retailer_classes", mode="before")
    @classmethod
    def _norm_lower(cls, v):
        return frozenset(str(x).strip().lower() for x in v)

    @field_validator("eligible_skus", mode="before")
    @classmethod
    def _norm_sku(cls, v):
        return frozenset(str(x).strip().upper() for x in v)

    @model_validator(mode="after")
    def _check(self) -> Scheme:
        if self.valid_from > self.valid_to:
            raise ValueError(f"valid_from {self.valid_from} is after valid_to {self.valid_to}")
        if self.claim_deadline is not None and self.claim_deadline < self.valid_to:
            raise ValueError("claim_deadline is before the scheme ends")
        for prev, cur in zip(self.slabs, self.slabs[1:]):
            if prev.max_qty is None:
                raise ValueError("only the last slab may be open-ended")
            if cur.min_qty <= prev.max_qty:
                raise ValueError(f"slabs overlap or are unsorted: {prev.min_qty}-{prev.max_qty} then {cur.min_qty}")
        missing = [f for f in EVIDENCED_FIELDS if not self.field_evidence.get(f)]
        if missing:
            raise ValueError(f"no evidence for: {', '.join(missing)}")
        if self.tax_treatment is not None and not self.field_evidence.get("tax_treatment"):
            raise ValueError("no evidence for: tax_treatment")
        return self

    def slab_for(self, qty: int) -> Slab | None:
        """The slab containing qty, or None below the first slab. Gaps between slabs also give None."""
        return next((s for s in self.slabs if s.contains(qty)), None)

    def in_window(self, day: dt.date) -> bool:
        return self.valid_from <= day <= self.valid_to
