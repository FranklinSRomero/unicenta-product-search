"""Mapeo de filas de MariaDB a tipos de dominio."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional


def mysql_bit_to_bool(value: Any) -> bool:
    """Convertir BIT(1) / TINYINT(1) / bool / bytes a bool de forma segura.

    PyMySQL puede devolver:
    - int: 0 o 1
    - bool: True/False
    - bytes: b'\\x00' o b'\\x01'
    - bytearray: bytearray(b'\\x00')
    - None
    """
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, (bytes, bytearray)):
        if len(value) == 0:
            return False
        return value[0] != 0
    if isinstance(value, str):
        return value.lower() in ("1", "true", "yes", "y", "t")
    return bool(value)


def mysql_decimal(value: Any) -> Decimal:
    """Convertir valor numérico de MariaDB a Decimal de forma segura."""
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        return Decimal(value)
    if isinstance(value, (bytes, bytearray)):
        return Decimal(value.decode())
    return Decimal(str(value))


def mysql_str(value: Any) -> str:
    """Convertir a string manejando None y bytes."""
    if value is None:
        return ""
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    return str(value)


def mysql_datetime(value: Any) -> Optional[datetime]:
    """Convertir a datetime manejando None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def mysql_int(value: Any) -> int:
    """Convertir a int manejando None."""
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, (bytes, bytearray)):
        return int.from_bytes(value, "little")
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return int(value)
