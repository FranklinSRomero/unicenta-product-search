"""Pruebas unitarias para row_mapping (BIT(1), Decimal, etc.)."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pytest
from consulta_productos.database.row_mapping import (
    mysql_bit_to_bool,
    mysql_datetime,
    mysql_decimal,
    mysql_int,
    mysql_str,
)


class TestMysqlBitToBool:
    """Pruebas para conversion de BIT(1) a bool."""

    @pytest.mark.unit
    def test_none(self) -> None:
        assert mysql_bit_to_bool(None) is False

    @pytest.mark.unit
    def test_zero_int(self) -> None:
        assert mysql_bit_to_bool(0) is False

    @pytest.mark.unit
    def test_one_int(self) -> None:
        assert mysql_bit_to_bool(1) is True

    @pytest.mark.unit
    def test_false_bool(self) -> None:
        assert mysql_bit_to_bool(False) is False

    @pytest.mark.unit
    def test_true_bool(self) -> None:
        assert mysql_bit_to_bool(True) is True

    @pytest.mark.unit
    def test_zero_bytes(self) -> None:
        assert mysql_bit_to_bool(b"\x00") is False

    @pytest.mark.unit
    def test_one_bytes(self) -> None:
        assert mysql_bit_to_bool(b"\x01") is True

    @pytest.mark.unit
    def test_zero_bytearray(self) -> None:
        assert mysql_bit_to_bool(bytearray(b"\x00")) is False

    @pytest.mark.unit
    def test_one_bytearray(self) -> None:
        assert mysql_bit_to_bool(bytearray(b"\x01")) is True

    @pytest.mark.unit
    def test_str_one(self) -> None:
        assert mysql_bit_to_bool("1") is True

    @pytest.mark.unit
    def test_str_zero(self) -> None:
        assert mysql_bit_to_bool("0") is False

    @pytest.mark.unit
    def test_empty_bytes(self) -> None:
        assert mysql_bit_to_bool(b"") is False


class TestMysqlDecimal:
    """Pruebas para conversion a Decimal."""

    @pytest.mark.unit
    def test_none(self) -> None:
        assert mysql_decimal(None) == Decimal("0")

    @pytest.mark.unit
    def test_int(self) -> None:
        assert mysql_decimal(42) == Decimal("42")

    @pytest.mark.unit
    def test_float(self) -> None:
        assert mysql_decimal(10.5) == Decimal("10.5")

    @pytest.mark.unit
    def test_string(self) -> None:
        assert mysql_decimal("10.50") == Decimal("10.50")

    @pytest.mark.unit
    def test_decimal_passthrough(self) -> None:
        d = Decimal("99.99")
        assert mysql_decimal(d) is d

    @pytest.mark.unit
    def test_bytes(self) -> None:
        assert mysql_decimal(b"123.45") == Decimal("123.45")

    @pytest.mark.unit
    def test_float_avoids_binary_rounding_issues(self) -> None:
        # str(0.1 + 0.2) devuelve '0.30000000000000004' en Python
        # mysql_decimal preserva exactamente lo que recibe del driver
        result = mysql_decimal(0.1 + 0.2)
        assert result == Decimal("0.30000000000000004")

    @pytest.mark.unit
    def test_large_number(self) -> None:
        assert mysql_decimal(999999999.99) == Decimal("999999999.99")

    @pytest.mark.unit
    def test_negative(self) -> None:
        assert mysql_decimal(-150) == Decimal("-150")


class TestMysqlStr:
    """Pruebas para conversion a string."""

    @pytest.mark.unit
    def test_none(self) -> None:
        assert mysql_str(None) == ""

    @pytest.mark.unit
    def test_string(self) -> None:
        assert mysql_str("hello") == "hello"

    @pytest.mark.unit
    def test_bytes(self) -> None:
        assert mysql_str(b"hello") == "hello"

    @pytest.mark.unit
    def test_int(self) -> None:
        assert mysql_str(42) == "42"

    @pytest.mark.unit
    def test_float(self) -> None:
        assert mysql_str(3.14) == "3.14"


class TestMysqlDatetime:
    """Pruebas para conversion a datetime."""

    @pytest.mark.unit
    def test_none(self) -> None:
        assert mysql_datetime(None) is None

    @pytest.mark.unit
    def test_datetime_passthrough(self) -> None:
        d = datetime(2024, 1, 15, 10, 30, 0)
        assert mysql_datetime(d) is d


class TestMysqlInt:
    """Pruebas para conversion a int."""

    @pytest.mark.unit
    def test_none(self) -> None:
        assert mysql_int(None) == 0

    @pytest.mark.unit
    def test_int(self) -> None:
        assert mysql_int(42) == 42

    @pytest.mark.unit
    def test_string(self) -> None:
        assert mysql_int("42") == 42
