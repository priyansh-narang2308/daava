"""DAAVA-009: Money and Quantity never touch floats and round in one place."""
from decimal import Decimal

import pytest
from pydantic import BaseModel, ValidationError

from apps.daava.backend.models.money import (Money, MoneyError, Quantity, QuantityError, Unit, fmt_inr,
                                  round_paise)


@pytest.mark.parametrize("text,expected", [
    ("12 hazaar", "12000"), ("12000", "12000"), ("₹12,000", "12000"), ("Rs. 1,200", "1200"),
    ("१२०००", "12000"), ("₹१,२००.५०", "1200.50"), ("dhai lakh", "250000"),
    ("1 lakh 20 hazaar", "120000"), ("25k", "25000"), ("45,000.00", "45000"),
])
def test_parsing(text, expected):
    assert Money(text) == Money(expected) == Money(Decimal(expected))


def test_acceptance_examples():
    assert Money("12 hazaar") == Money("12000")
    assert fmt_inr(Money("12000")) == "₹12,000.00"


@pytest.mark.parametrize("bad", [12.5, 0.1, True, float("nan")])
def test_float_and_bool_rejected(bad):
    with pytest.raises(MoneyError):
        Money(bad)


def test_float_rejected_in_arithmetic():
    with pytest.raises(MoneyError):
        Money("10") * 1.5
    with pytest.raises(TypeError):
        Money("10") + 5  # only Money + Money


@pytest.mark.parametrize("bad", ["", "abc", "12 chai", "1.2.3"])
def test_unreadable_text_rejected(bad):
    with pytest.raises(MoneyError):
        Money(bad)


def test_rounding_only_through_helper():
    raw = Money("2.125") * 3
    assert raw.amount == Decimal("6.375")  # exact until asked
    assert raw.rounded() == Money("6.38")
    assert round_paise(Decimal("2.345")) == Decimal("2.35")  # HALF_UP, not banker's
    assert round_paise(Decimal("-2.345")) == Decimal("-2.35")


def test_arithmetic_returns_money():
    total = sum([Money("1200"), Money("525"), Money("600")])
    assert isinstance(total, Money) and total == Money("2325")
    assert Money("1200") - Money("450") == Money("750")
    assert Money("15") * Quantity(60) == Money("900")
    assert 3 * Money("20") == Money("60")
    assert Money("25000") >= Money("25000.00") and Money("0") == 0 and not Money("0")


@pytest.mark.parametrize("value,text", [
    ("1234567.5", "₹12,34,567.50"), ("45000", "₹45,000.00"), ("999", "₹999.00"),
    ("-1000", "-₹1,000.00"), ("0.005", "₹0.01"),
])
def test_indian_formatting(value, text):
    assert fmt_inr(Money(value)) == text


def test_money_is_immutable_and_hashable():
    m = Money("10")
    with pytest.raises(AttributeError):
        m.x = 1
    assert len({Money("10"), Money("10.00")}) == 1


class _Line(BaseModel):
    amount: Money
    qty: Quantity


def test_pydantic_fields_reject_float_and_serialise_as_string():
    line = _Line(amount="1,200", qty="60 peti")
    assert line.amount == Money("1200") and line.qty == Quantity(60, Unit.CASE)
    assert line.model_dump(mode="json") == {"amount": "1200", "qty": {"value": 60, "unit": "case"}}
    assert _Line.model_validate_json(line.model_dump_json()) == line
    with pytest.raises(ValidationError):
        _Line(amount=1200.0, qty=60)
    with pytest.raises(ValidationError):
        _Line(amount="1200", qty=60.0)


@pytest.mark.parametrize("text,value,unit", [
    ("60 peti", 60, Unit.CASE), ("६० पेटी", 60, Unit.CASE), ("35", 35, Unit.CASE),
    ("120 pcs", 120, Unit.PIECE), ("1,800 cases", 1800, Unit.CASE),
])
def test_quantity_parsing(text, value, unit):
    q = Quantity(text)
    assert (q.value, q.unit) == (value, unit)


@pytest.mark.parametrize("bad", [2.5, "2.5", "dhai peti", "-3", "10 kg", Decimal("0.5")])
def test_fractional_negative_or_unknown_quantity_rejected(bad):
    with pytest.raises(QuantityError):
        Quantity(bad)


def test_quantity_arithmetic_and_units():
    assert Quantity(60) - Quantity(20) == Quantity(40)
    assert Quantity(2).to_pieces(24) == Quantity(48, Unit.PIECE)
    with pytest.raises(QuantityError):
        Quantity(1) + Quantity(1, Unit.PIECE)
    with pytest.raises(QuantityError):
        Quantity(10) - Quantity(20)  # never negative
