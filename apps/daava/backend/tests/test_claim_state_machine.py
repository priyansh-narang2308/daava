"""DAAVA-012: claim status state machine, checked over the full status x status table."""
import datetime as dt
import itertools

import pytest
from pydantic import ValidationError

from apps.daava.backend.models.claim import (HUMAN_ONLY, TRANSITIONS, Actor, ActorKind, Claim, ClaimLine,
                                             ClaimStatus, IllegalTransition)
from apps.daava.backend.models.evidence import EvidenceRef
from apps.daava.backend.models.money import Money

S = ClaimStatus
HUMAN = Actor(kind=ActorKind.HUMAN, id="approver-1")
SYSTEM = Actor(kind=ActorKind.SYSTEM, id="pipeline")
PLANNER = Actor(kind=ActorKind.PLANNER, id="qwen3.5:2b")
MSG = "Namaste bhaiya, Sharma Kirana se. November mein crunchy bites bada pack 60 peti liya tha"


def line(line_id="L1", amount=None, **kw):
    ev = EvidenceRef.from_text("msg:wamid.FAKE1", MSG, "crunchy bites bada pack 60 peti")
    return ClaimLine(line_id=line_id, sku_code="kf-cb-200", claimed_qty="60 peti",
                     invoice_refs=["ntl / 26-27 / 1142"], evidence=[ev], amount=amount, **kw)


def new_claim(**kw):
    return Claim(id="C-0001", scheme_id="SCH-KF-2026-11", party_id="R-01", received_on="2026-12-02",
                 lines=[line(amount="1200")], source_message_ids=["wamid.FAKE1"], **kw)


# path from DRAFT to each status, using legal moves only
PATHS = {
    S.DRAFT: [],
    S.NEEDS_CLARIFICATION: [S.NEEDS_CLARIFICATION],
    S.ON_HOLD: [S.ON_HOLD],
    S.PENDING_APPROVAL: [S.PENDING_APPROVAL],
    S.APPROVED: [S.PENDING_APPROVAL, S.APPROVED],
    S.REJECTED: [S.PENDING_APPROVAL, S.REJECTED],
    S.SUBMITTED: [S.PENDING_APPROVAL, S.APPROVED, S.SUBMITTED],
    S.NO_ENTITLEMENT: [S.NO_ENTITLEMENT],
}


def move(claim, to, actor=None):
    actor = actor or (HUMAN if to in HUMAN_ONLY else SYSTEM)
    kw = {"approval_id": "APR-1", "dossier_version": claim.version} if to is S.APPROVED else {}
    return claim.transition(to, actor, f"to {to.value}", **kw)


def claim_in(status):
    c = new_claim()
    for step in PATHS[status]:
        move(c, step)
    assert c.status is status
    return c


@pytest.mark.parametrize("src,dst", list(itertools.product(S, S)))
def test_full_transition_table(src, dst):
    c = claim_in(src)
    if dst in TRANSITIONS[src]:
        move(c, dst)
        assert c.status is dst and c.history[-1].from_status is src
    else:
        with pytest.raises(IllegalTransition):
            move(c, dst)
        assert c.status is src


def test_draft_to_approved_directly_raises():
    with pytest.raises(IllegalTransition, match="DRAFT -> APPROVED"):
        new_claim().transition(S.APPROVED, HUMAN, "looks fine", approval_id="APR-1", dossier_version=1)


@pytest.mark.parametrize("to", sorted(HUMAN_ONLY))
def test_money_decisions_need_a_human(to):
    c = claim_in(S.PENDING_APPROVAL)
    with pytest.raises(IllegalTransition, match="human"):
        c.transition(to, SYSTEM, "auto", approval_id="APR-1", dossier_version=c.version)


def test_planner_never_moves_a_claim():
    with pytest.raises(IllegalTransition, match="planner"):
        new_claim().transition(S.PENDING_APPROVAL, PLANNER, "the model thinks so")


def test_approval_needs_id_and_current_dossier_version():
    c = claim_in(S.PENDING_APPROVAL)
    with pytest.raises(IllegalTransition, match="approval id"):
        c.transition(S.APPROVED, HUMAN, "ok", dossier_version=c.version)
    with pytest.raises(IllegalTransition, match="dossier v0"):
        c.transition(S.APPROVED, HUMAN, "ok", approval_id="APR-1", dossier_version=0)
    rec = c.transition(S.APPROVED, HUMAN, "ok", approval_id="APR-1", dossier_version=1)
    assert rec.approval_id == "APR-1" and rec.dossier_version == 1


def test_changing_an_approved_claim_voids_the_approval():
    c = claim_in(S.APPROVED)
    c.replace_lines([line(amount="1000")], HUMAN, "approver reduced quantity")
    assert c.status is S.PENDING_APPROVAL and c.version == 2
    assert c.history[-1].reason.startswith("approval void")
    with pytest.raises(IllegalTransition, match="dossier v1"):
        c.transition(S.APPROVED, HUMAN, "old approval", approval_id="APR-1", dossier_version=1)


def test_modifying_pending_claim_returns_it_to_draft():
    c = claim_in(S.PENDING_APPROVAL)
    c.replace_lines([line(amount="1200")], HUMAN, "MODIFY: fix SKU")
    assert c.status is S.DRAFT and c.version == 2


@pytest.mark.parametrize("status", [S.REJECTED, S.SUBMITTED, S.NO_ENTITLEMENT])
def test_terminal_claims_cannot_change(status):
    c = claim_in(status)
    assert c.is_terminal and not c.allowed_next()
    with pytest.raises(IllegalTransition):
        c.replace_lines([line()], HUMAN, "late edit")


def test_status_cannot_be_assigned_directly():
    c = new_claim()
    for field, value in [("status", S.APPROVED), ("version", 9), ("history", ()), ("lines", ())]:
        with pytest.raises(AttributeError):
            setattr(c, field, value)


def test_every_line_needs_evidence():
    with pytest.raises(ValidationError, match="at least 1"):
        ClaimLine(line_id="L1", sku_code="KF-CB-200", claimed_qty=60, evidence=[])


def test_reason_required_and_history_recorded():
    c = new_claim()
    with pytest.raises(IllegalTransition, match="reason"):
        c.transition(S.ON_HOLD, SYSTEM, "  ")
    at = dt.datetime(2026, 12, 2, 10, 0, tzinfo=dt.timezone.utc)
    c.transition(S.ON_HOLD, SYSTEM, "R-101_DATE_EXPIRED", at=at)
    assert c.history[-1].at == at and c.history[-1].actor == SYSTEM


def test_round_trip_and_consistency_check():
    c = claim_in(S.SUBMITTED)
    again = Claim.model_validate_json(c.model_dump_json())
    assert again.status is S.SUBMITTED and len(again.history) == 3
    data = c.model_dump()
    data["status"] = "DRAFT"
    with pytest.raises(ValidationError, match="does not match history"):
        Claim.model_validate(data)


def test_totals_and_normalised_refs():
    c = Claim(id="C-2", scheme_id="S", party_id="R-03", received_on="2026-12-02",
              lines=[line("L1", amount="600"), line("L2", amount="600", held_amount="0")])
    assert c.total == Money("1200")
    assert c.lines[0].invoice_refs == ("NTL/26/27/1142",)
    with pytest.raises(ValidationError, match="duplicate line_id"):
        Claim(id="C-3", scheme_id="S", party_id="R-03", received_on="2026-12-02", lines=[line(), line()])
