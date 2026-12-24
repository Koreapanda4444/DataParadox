"""Lossless count parsing before any fixed-width aggregation."""

import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction


class NumericError(ValueError):
    pass


def integer(value) -> int:
    if isinstance(value, bool) or not re.fullmatch(r"[+-]?\d+", str(value)):
        raise NumericError("expected_integer_count")
    return int(value)


def rational(value) -> Fraction:
    if isinstance(value, bool) or value is None:
        raise NumericError("expected_finite_numeric")
    try:
        parsed = Decimal(str(value))
    except InvalidOperation as exc:
        raise NumericError("expected_finite_numeric") from exc
    if not parsed.is_finite():
        raise NumericError("nonfinite_numeric")
    return Fraction(parsed)


def sign(value) -> int:
    return (value > 0) - (value < 0)


def exact(value: Fraction) -> dict:
    return {"numerator":value.numerator,"denominator":value.denominator}
