"""Tests for app.utils.money conversion helpers."""

from decimal import Decimal

from app.utils.money import paise_to_rupees, rupees_to_paise


def test_rupees_to_paise_basic() -> None:
    assert rupees_to_paise("100") == 10000
    assert rupees_to_paise("4299") == 429900


def test_rupees_to_paise_with_decimal_input() -> None:
    assert rupees_to_paise(Decimal("99.50")) == 9950


def test_paise_to_rupees_basic() -> None:
    assert paise_to_rupees(10000) == Decimal("100.00")
    assert paise_to_rupees(429900) == Decimal("4299.00")


def test_round_trip_conversion() -> None:
    original = Decimal("1234.56")
    paise = rupees_to_paise(original)
    back = paise_to_rupees(paise)
    assert back == original
