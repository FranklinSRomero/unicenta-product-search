"""Pruebas de normalización y presentación de valores monetarios."""
from __future__ import annotations

from decimal import Decimal

import pytest
from consulta_productos.domain.money import format_cop, parse_currency


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("5000", Decimal("5000")),
        ("$ 5.000", Decimal("5000")),
        ("COP 1.234.567", Decimal("1234567")),
        ("1.234,50", Decimal("1234.50")),
        ("1,234.50", Decimal("1234.50")),
        ("$12.500,75", Decimal("12500.75")),
    ],
)
def test_parse_currency_accepts_common_user_formats(raw: str, expected: Decimal) -> None:
    assert parse_currency(raw) == expected


@pytest.mark.unit
def test_parse_currency_rejects_empty_and_negative_values() -> None:
    assert parse_currency("") is None
    assert parse_currency("texto") is None
    assert parse_currency("-100") is None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("0"), "$0"),
        (Decimal("12500"), "$12.500"),
        (Decimal("12500.5"), "$12.500,50"),
    ],
)
def test_format_cop_uses_colombian_grouping(value: Decimal, expected: str) -> None:
    assert format_cop(value) == expected
