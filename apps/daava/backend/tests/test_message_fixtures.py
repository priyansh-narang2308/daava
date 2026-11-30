"""DAAVA-019: schema, counts and label consistency of data/messages/messages.jsonl.

Labels are hand-written (scripts/make_messages.py). Here every money label is
recomputed from the raw CSV files with a ten-line calculator that shares no code
with the rules engine; then the engine is checked against the labels. Small n
(54 fictional messages): this checks the fixtures, it is not an accuracy claim.
"""
import csv
import datetime as dt
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[2] / "data"
ROWS = [json.loads(line) for line in (DATA / "messages" / "messages.jsonl").read_text(encoding="utf-8").splitlines()]
SKUS = {r["code"] for r in csv.DictReader(open(DATA / "catalogs" / "skus.csv", encoding="utf-8"))}
PARTIES = {r["phone"]: r["id"] for r in csv.DictReader(open(DATA / "catalogs" / "parties.csv", encoding="utf-8"))}
LEDGER = list(csv.DictReader(open(DATA / "ledgers" / "ledger_2026-11.csv", encoding="utf-8")))
TRUTH = json.loads((DATA / "circulars" / "SCH-KF-2026-11.truth.json").read_text(encoding="utf-8"))
STATUSES = {"PENDING_APPROVAL", "ON_HOLD", "NO_ENTITLEMENT", "NEEDS_CLARIFICATION"}
INVOICE = re.compile(r"NTL/\d\d-\d\d/\d+")


def test_schema():
    keys = {"id", "group", "origin", "language", "sender", "text", "ambiguous", "expect", "tags"}
    exp_keys = {"party", "sku_text", "options", "sku", "qty", "status", "amount"}
    for r in ROWS:
        assert set(r) == keys and set(r["expect"]) == exp_keys, r["id"]
        e = r["expect"]
        assert r["language"] in {"en", "hi-Latn", "hi-Deva"} and e["status"] in STATUSES
        assert e["party"] == "ABSTAIN" or e["party"] in PARTIES.values()
        assert e["sku_text"] == "ABSTAIN" or e["sku_text"] in SKUS
        assert e["sku"] is None or e["sku"] in SKUS
        assert set(e["options"]) <= SKUS and (e["options"] == [] or e["sku_text"] == "ABSTAIN")
        assert e["qty"] is None or (isinstance(e["qty"], int) and e["qty"] > 0)
        assert (e["amount"] is None) == (e["status"] == "NEEDS_CLARIFICATION"), r["id"]
        if r["sender"] in PARTIES and e["party"] != "ABSTAIN":
            assert e["party"] == PARTIES[r["sender"]]


def test_ids_unique_and_language_counts():
    assert len({r["id"] for r in ROWS}) == len(ROWS) and 40 <= len(ROWS) <= 60
    langs = Counter(r["language"] for r in ROWS)
    assert all(langs[lang] >= 12 for lang in ("en", "hi-Latn", "hi-Deva")), langs
    assert sum(r["ambiguous"] for r in ROWS) >= 8


def test_language_label_matches_script():
    for r in ROWS:
        has_deva = bool(re.search(r"[ऀ-ॿ]", r["text"]))
        assert has_deva == (r["language"] == "hi-Deva"), r["id"]


def test_variants_share_label_with_their_base():
    by_group = {}
    for r in ROWS:
        by_group.setdefault(r["group"], []).append(r)
    for members in by_group.values():
        assert len({json.dumps(m["expect"], sort_keys=True) for m in members}) == 1


def _available(party: str, sku: str, refs: list[str]) -> tuple[int, bool]:
    """Cases the books support and whether a cited invoice falls outside the window. Independent of the engine."""
    lo, hi = dt.date.fromisoformat(TRUTH["valid_from"]), dt.date.fromisoformat(TRUTH["valid_to"])
    credited = {r["settles"] for r in LEDGER if r["kind"] == "credit_note"}
    lines = [r for r in LEDGER if r["kind"] == "invoice" and r["party_id"] == party and r["sku_code"] == sku]
    if refs:
        lines = [r for r in lines if r["ref"] in refs]
    outside = any(not lo <= dt.date.fromisoformat(r["date"]) <= hi for r in lines)
    counted = [r for r in lines if lo <= dt.date.fromisoformat(r["date"]) <= hi
               and f"{r['ref']}#{r['line_no']}" not in credited]
    return sum(int(r["qty_cases"]) for r in counted), outside


def _rate(qty: int) -> Decimal:
    for s in TRUTH["slabs"]:
        if qty >= s["min_qty"] and (s["max_qty"] is None or qty <= s["max_qty"]):
            return Decimal(s["payout_per_unit"])
    return Decimal(0)


@pytest.mark.parametrize("r", [r for r in ROWS if r["expect"]["amount"] is not None], ids=lambda r: r["id"])
def test_money_labels_recomputed_independently(r):
    e = r["expect"]
    if e["sku"] not in TRUTH["eligible_skus"]:
        assert (e["status"], e["amount"]) == ("NO_ENTITLEMENT", "0")
        return
    avail, outside = _available(e["party"], e["sku"], INVOICE.findall(r["text"]))
    eligible = avail if e["qty"] is None else min(e["qty"], avail)
    amount = _rate(eligible) * eligible
    if outside or avail == 0:
        assert (e["status"], e["amount"]) == ("ON_HOLD", "0")
    elif amount == 0:
        assert (e["status"], e["amount"]) == ("NO_ENTITLEMENT", "0")
    else:
        assert (e["status"], Decimal(e["amount"])) == ("PENDING_APPROVAL", amount)


@pytest.mark.parametrize("r", [r for r in ROWS if r["expect"]["amount"] is not None], ids=lambda r: r["id"])
def test_rules_engine_agrees_with_labels(r):
    """Given the labelled party/SKU/qty, the deterministic engine must reach the labelled status and amount."""
    from apps.daava.backend.ingestion.world import load_world
    from apps.daava.backend.models.erp import normalise_invoice_no
    from apps.daava.backend.models.money import Money
    from apps.daava.backend.rules.engine import LedgerView, LineInput, claim_status, evaluate_line

    w = _world(load_world)
    e = r["expect"]
    scheme = next(iter(w.schemes.values()))
    refs = tuple(normalise_invoice_no(x) for x in INVOICE.findall(r["text"]))
    view = LedgerView(tuple(w.lines_for(e["party"], e["sku"])), credited=frozenset(w.credited_keys()),
                      line_evidence=w.line_evidence)
    dec = evaluate_line(scheme, LineInput(w.parties[e["party"]], e["sku"], e["qty"], dt.date(2026, 12, 2), refs), view)
    assert claim_status([dec]).value == e["status"], dec.reason_codes
    assert dec.amount == Money(e["amount"])


_W = {}


def _world(load_world):
    if "w" not in _W:
        _W["w"] = load_world(DATA)
    return _W["w"]
