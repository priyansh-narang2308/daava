"""Money and quantity value types (DAAVA-009).

Rules (RULES_SPEC.md §0):
* Money is `decimal.Decimal` in INR. A float is rejected everywhere, including
  inside Pydantic models, so binary rounding never touches an amount.
* Money keeps its exact value; rounding to paise happens only through
  `round_paise()`, once, on a line's final amount.
* Quantities are whole numbers of cases or pieces. A fractional or negative
  count is invalid input, not something to round.
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from enum import Enum
from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from kit.india import parse_amount, to_ascii_digits

PAISE = Decimal("0.01")
_PLAIN = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_CURRENCY = re.compile(r"₹|\brs\.?|\binr\b|rupees?|रुपये|rupaye", re.IGNORECASE)


class MoneyError(ValueError):
    """Raised for float input, unparseable text or invalid arithmetic."""


def round_paise(value: Decimal) -> Decimal:
    """The only rounding helper: ROUND_HALF_UP to 0.01."""
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def _to_decimal(value: Any) -> Decimal:
    if isinstance(value, bool) or isinstance(value, float):
        raise MoneyError(f"{type(value).__name__} is not accepted for money; pass a str, int or Decimal")
    if isinstance(value, Money):
        return value.amount
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise MoneyError("money must be finite")
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        text = _CURRENCY.sub(" ", to_ascii_digits(value)).strip()
        if _PLAIN.fullmatch(text):  # plain numbers never go through float
            return Decimal(text.replace(",", ""))
        parsed = parse_amount(value)  # Hinglish words: "12 hazaar", "dhai lakh"
        if parsed is None:
            raise MoneyError(f"cannot read an amount from {value!r}")
        # kit.india returns a float; its shortest repr is exact for amounts of this size.
        return Decimal(repr(parsed))
    raise MoneyError(f"cannot make money from {type(value).__name__}")


def _group_indian(whole: str) -> str:
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"(\d)(?=(\d{2})+$)", r"\1,", head)
    return f"{head},{tail}" if head else tail


def fmt_inr(value: Money | Decimal, symbol: bool = True) -> str:
    """Indian grouping, always two decimals: 1234567.5 -> ₹12,34,567.50.

    Decimal counterpart of kit.india.fmt_inr (which takes floats and drops '.00').
    """
    amount = round_paise(value.amount if isinstance(value, Money) else value)
    whole, frac = f"{abs(amount):.2f}".split(".")
    return ("-" if amount < 0 else "") + ("₹" if symbol else "") + f"{_group_indian(whole)}.{frac}"


class Money:
    """An exact INR amount. Immutable, hashable, usable as a Pydantic field."""

    __slots__ = ("_amount",)

    def __init__(self, value: Any = 0):
        object.__setattr__(self, "_amount", _to_decimal(value))

    def __setattr__(self, *_):
        raise AttributeError("Money is immutable")

    @property
    def amount(self) -> Decimal:
        return self._amount

    def rounded(self) -> Money:
        return Money(round_paise(self._amount))

    # arithmetic ------------------------------------------------------------
    def __add__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self._amount + other._amount)

    def __radd__(self, other: Any) -> Money:  # lets sum() start from 0
        if other == 0:
            return self
        return NotImplemented

    def __sub__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self._amount - other._amount)

    def __mul__(self, factor: Any) -> Money:
        if isinstance(factor, (float, bool, Money)):
            raise MoneyError(f"cannot multiply money by {type(factor).__name__}")
        if isinstance(factor, Quantity):
            factor = factor.value
        if not isinstance(factor, (int, Decimal)):
            return NotImplemented
        return Money(self._amount * factor)

    __rmul__ = __mul__

    def __neg__(self) -> Money:
        return Money(-self._amount)

    # comparison ------------------------------------------------------------
    def _cmp(self, other: Any) -> Decimal:
        if isinstance(other, Money):
            return other._amount
        if isinstance(other, int) and not isinstance(other, bool) and other == 0:
            return Decimal(0)
        raise TypeError("compare Money with Money (or 0)")

    def __eq__(self, other: Any) -> bool:
        try:
            return self._amount == self._cmp(other)
        except TypeError:
            return NotImplemented

    def __lt__(self, other: Any) -> bool:
        return self._amount < self._cmp(other)

    def __le__(self, other: Any) -> bool:
        return self._amount <= self._cmp(other)

    def __gt__(self, other: Any) -> bool:
        return self._amount > self._cmp(other)

    def __ge__(self, other: Any) -> bool:
        return self._amount >= self._cmp(other)

    def __hash__(self) -> int:
        return hash(("Money", self._amount))

    def __bool__(self) -> bool:
        return self._amount != 0

    def __repr__(self) -> str:
        return f"Money('{self._amount}')"

    def __str__(self) -> str:
        return fmt_inr(self)

    # pydantic --------------------------------------------------------------
    @classmethod
    def __get_pydantic_core_schema__(cls, _source: Any, _handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        def validate(v: Any) -> Money:
            try:
                return v if isinstance(v, Money) else Money(v)
            except MoneyError as e:
                raise ValueError(str(e)) from e

        return core_schema.no_info_plain_validator_function(
            validate,
            serialization=core_schema.plain_serializer_function_ser_schema(lambda m: str(m.amount)),
            json_schema_input_schema=core_schema.str_schema(),
        )


class Unit(str, Enum):
    CASE = "case"
    PIECE = "piece"


_UNIT_WORDS = {
    Unit.CASE: {"case", "cases", "cs", "peti", "petti", "पेटी", "box", "boxes", "carton", "cartons", "ctn"},
    Unit.PIECE: {"piece", "pieces", "pc", "pcs", "packet", "packets", "pkt", "nag", "नग"},
}


class QuantityError(ValueError):
    """Raised for float, fractional, negative or unreadable quantities."""


class Quantity:
    """A whole, non-negative count of cases or pieces. Immutable; usable as a Pydantic field."""

    __slots__ = ("_value", "_unit")

    def __init__(self, value: Any, unit: Unit | str = Unit.CASE):
        unit = Unit(unit)
        if isinstance(value, (float, bool)):
            raise QuantityError(f"{type(value).__name__} is not accepted for a quantity")
        if isinstance(value, str):
            value, unit = _parse_quantity(value, unit)
        try:
            d = Decimal(value)
        except (InvalidOperation, TypeError) as e:
            raise QuantityError(f"cannot read a quantity from {value!r}") from e
        if not d.is_finite() or d != d.to_integral_value():
            raise QuantityError(f"{value} {unit.value}s is not a whole count")
        if d < 0:
            raise QuantityError("quantity cannot be negative")
        object.__setattr__(self, "_value", int(d))
        object.__setattr__(self, "_unit", unit)

    def __setattr__(self, *_):
        raise AttributeError("Quantity is immutable")

    @property
    def value(self) -> int:
        return self._value

    @property
    def unit(self) -> Unit:
        return self._unit

    def to_pieces(self, pack_size: int) -> Quantity:
        if self._unit is Unit.PIECE:
            return self
        if not isinstance(pack_size, int) or pack_size <= 0:
            raise QuantityError("pack_size must be a positive int")
        return Quantity(self._value * pack_size, Unit.PIECE)

    def _same(self, other: Any) -> Quantity:
        if not isinstance(other, Quantity):
            raise TypeError("expected Quantity")
        if other._unit is not self._unit:
            raise QuantityError(f"cannot combine {self._unit.value} with {other._unit.value}")
        return other

    def __add__(self, other: Quantity) -> Quantity:
        return Quantity(self._value + self._same(other)._value, self._unit)

    def __sub__(self, other: Quantity) -> Quantity:
        return Quantity(self._value - self._same(other)._value, self._unit)

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, Quantity) and (self._value, self._unit) == (other._value, other._unit)

    def __lt__(self, other: Quantity) -> bool:
        return self._value < self._same(other)._value

    def __le__(self, other: Quantity) -> bool:
        return self._value <= self._same(other)._value

    def __hash__(self) -> int:
        return hash(("Quantity", self._value, self._unit))

    def __repr__(self) -> str:
        return f"Quantity({self._value}, '{self._unit.value}')"

    def __str__(self) -> str:
        return f"{self._value} {self._unit.value}{'' if self._value == 1 else 's'}"

    @classmethod
    def __get_pydantic_core_schema__(cls, _source: Any, _handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        def validate(v: Any) -> Quantity:
            try:
                if isinstance(v, Quantity):
                    return v
                if isinstance(v, dict):
                    return Quantity(v.get("value"), v.get("unit", Unit.CASE))
                return Quantity(v)
            except QuantityError as e:
                raise ValueError(str(e)) from e

        return core_schema.no_info_plain_validator_function(
            validate,
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda q: {"value": q.value, "unit": q.unit.value}),
            json_schema_input_schema=core_schema.typed_dict_schema({
                "value": core_schema.typed_dict_field(core_schema.int_schema(ge=0)),
                "unit": core_schema.typed_dict_field(core_schema.literal_schema(["case", "piece"])),
            }),
        )


def _parse_quantity(text: str, default_unit: Unit) -> tuple[str, Unit]:
    """'60 peti' -> ('60', CASE); '६० पेटी' -> ('60', CASE); '120 pcs' -> ('120', PIECE)."""
    t = to_ascii_digits(text).strip().lower()
    m = re.fullmatch(r"(-?\d[\d,]*(?:\.\d+)?)\s*(\S+)?", t)
    if not m:
        raise QuantityError(f"cannot read a quantity from {text!r}")
    number, word = m.group(1).replace(",", ""), m.group(2)
    if word is None:
        return number, default_unit
    for unit, words in _UNIT_WORDS.items():
        if word in words:
            return number, unit
    raise QuantityError(f"unknown unit {word!r} in {text!r}")
