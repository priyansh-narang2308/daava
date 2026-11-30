"""Claim, claim lines and the claim status state machine (DAAVA-012).

Status only changes through `Claim.transition(to, actor, reason)`, which checks
an explicit table. Money is never committed without a person: APPROVED and
REJECTED need a human actor, and APPROVED also needs an approval id for the
exact dossier version (RULES_SPEC §7). Changing the lines of an approved claim
voids the approval.
"""
from __future__ import annotations

import datetime as dt
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .erp import normalise_invoice_no
from .evidence import EvidenceRef
from .money import Money, Quantity

__all__ = ["Actor", "ActorKind", "Claim", "ClaimLine", "ClaimStatus", "EvidenceRef", "IllegalTransition",
           "TRANSITIONS", "HUMAN_ONLY", "Transition"]


class ClaimStatus(str, Enum):
    DRAFT = "DRAFT"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"
    ON_HOLD = "ON_HOLD"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUBMITTED = "SUBMITTED"
    NO_ENTITLEMENT = "NO_ENTITLEMENT"  # every line not eligible; automatic and final (RULES_SPEC §1)


S = ClaimStatus
TRANSITIONS: dict[ClaimStatus, frozenset[ClaimStatus]] = {
    S.DRAFT: frozenset({S.NEEDS_CLARIFICATION, S.ON_HOLD, S.PENDING_APPROVAL, S.NO_ENTITLEMENT}),
    S.NEEDS_CLARIFICATION: frozenset({S.DRAFT, S.ON_HOLD}),       # answer arrives -> re-evaluate; or give up
    S.ON_HOLD: frozenset({S.DRAFT, S.REJECTED}),                  # a person releases or rejects
    S.PENDING_APPROVAL: frozenset({S.APPROVED, S.REJECTED, S.DRAFT}),  # DRAFT = approver asked to modify
    S.APPROVED: frozenset({S.SUBMITTED, S.PENDING_APPROVAL}),     # PENDING = approval voided by a change
    S.REJECTED: frozenset(),
    S.SUBMITTED: frozenset(),
    S.NO_ENTITLEMENT: frozenset(),
}
HUMAN_ONLY = frozenset({S.APPROVED, S.REJECTED})
TERMINAL = frozenset(s for s, nxt in TRANSITIONS.items() if not nxt)
_GUARDED = frozenset({"status", "version", "history", "lines"})


class IllegalTransition(ValueError):
    pass


class ActorKind(str, Enum):
    HUMAN = "human"
    SYSTEM = "system"    # the deterministic pipeline
    PLANNER = "planner"  # the LLM planner: may propose, never moves a claim


class Actor(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: ActorKind
    id: str = Field(min_length=1)


class Transition(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    from_status: ClaimStatus
    to_status: ClaimStatus
    actor: Actor
    reason: str = Field(min_length=1)
    at: dt.datetime
    approval_id: str | None = None
    dossier_version: int | None = None


class ClaimLine(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    line_id: str = Field(min_length=1)
    sku_code: str = Field(min_length=1)
    claimed_qty: Quantity | None = None   # None for distributor-initiated runs (RULES_SPEC §6)
    invoice_refs: tuple[str, ...] = ()
    evidence: tuple[EvidenceRef, ...] = Field(min_length=1)
    # Filled by the rule engine (DAAVA-022…028); empty until evaluated.
    eligible_qty: Quantity | None = None
    amount: Money | None = None
    held_amount: Money | None = None
    reason_codes: tuple[str, ...] = ()

    @field_validator("sku_code")
    @classmethod
    def _sku(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("invoice_refs", mode="before")
    @classmethod
    def _refs(cls, v):
        return tuple(dict.fromkeys(normalise_invoice_no(str(r)) for r in v or ()))


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    scheme_id: str = Field(min_length=1)
    party_id: str = Field(min_length=1)
    received_on: dt.date
    lines: tuple[ClaimLine, ...] = Field(min_length=1)
    source_message_ids: tuple[str, ...] = ()
    status: ClaimStatus = ClaimStatus.DRAFT
    version: int = Field(default=1, ge=1)
    history: tuple[Transition, ...] = ()

    @model_validator(mode="after")
    def _consistent(self) -> Claim:
        ids = [ln.line_id for ln in self.lines]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate line_id")
        expected = self.history[-1].to_status if self.history else ClaimStatus.DRAFT
        if self.status is not expected:
            raise ValueError(f"status {self.status.value} does not match history ({expected.value})")
        return self

    def __setattr__(self, name: str, value: Any) -> None:
        if name in _GUARDED:
            raise AttributeError(f"{name} changes only through transition() or replace_lines()")
        super().__setattr__(name, value)

    def _set(self, name: str, value: Any) -> None:
        super().__setattr__(name, value)

    # ------------------------------------------------------------------ queries
    @property
    def total(self) -> Money:
        return sum((ln.amount for ln in self.lines if ln.amount is not None), Money(0))

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL

    def allowed_next(self) -> frozenset[ClaimStatus]:
        return TRANSITIONS[self.status]

    # ------------------------------------------------------------------ changes
    def transition(self, to: ClaimStatus | str, actor: Actor, reason: str, *, approval_id: str | None = None,
                   dossier_version: int | None = None, at: dt.datetime | None = None) -> Transition:
        to = ClaimStatus(to)
        if to not in TRANSITIONS[self.status]:
            raise IllegalTransition(f"{self.status.value} -> {to.value} is not allowed")
        if actor.kind is ActorKind.PLANNER:
            raise IllegalTransition("the planner cannot change a claim's status")
        if to in HUMAN_ONLY and actor.kind is not ActorKind.HUMAN:
            raise IllegalTransition(f"{to.value} needs a human actor")
        if not reason or not reason.strip():
            raise IllegalTransition("a reason is required")
        if to is ClaimStatus.APPROVED:
            if not approval_id:
                raise IllegalTransition("APPROVED needs an approval id")
            if dossier_version != self.version:
                raise IllegalTransition(f"approval is for dossier v{dossier_version}, claim is v{self.version}")
        record = Transition(from_status=self.status, to_status=to, actor=actor, reason=reason.strip(),
                            at=at or dt.datetime.now(dt.timezone.utc), approval_id=approval_id,
                            dossier_version=dossier_version if to is ClaimStatus.APPROVED else None)
        self._set("history", (*self.history, record))
        self._set("status", to)
        return record

    def replace_lines(self, lines: list[ClaimLine] | tuple[ClaimLine, ...], actor: Actor, reason: str) -> None:
        """New lines (clarification answer, approver edit, re-evaluation) make a new dossier version.

        A claim awaiting approval or on hold goes back to DRAFT for re-evaluation; an approved
        claim loses its approval (back to PENDING_APPROVAL, RULES_SPEC §7).
        """
        if self.is_terminal:
            raise IllegalTransition(f"claim is {self.status.value}; it cannot change")
        if actor.kind is ActorKind.PLANNER:
            raise IllegalTransition("the planner cannot edit a claim")
        new = tuple(ClaimLine.model_validate(ln) for ln in lines)
        if not new:
            raise ValueError("a claim needs at least one line")
        if len({ln.line_id for ln in new}) != len(new):
            raise ValueError("duplicate line_id")
        if self.status is ClaimStatus.APPROVED:
            self.transition(ClaimStatus.PENDING_APPROVAL, actor, f"approval void: {reason}")
        elif self.status in (ClaimStatus.PENDING_APPROVAL, ClaimStatus.ON_HOLD):
            self.transition(ClaimStatus.DRAFT, actor, reason)
        self._set("lines", new)
        self._set("version", self.version + 1)
