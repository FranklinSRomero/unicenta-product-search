"""Utilidades para entrada y presentación de valores monetarios en pesos."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Optional

_CURRENCY_PREFIX_RE = re.compile(r"(?i)\b(?:cop)\b|\$")
_ALLOWED_RE = re.compile(r"^[0-9.,\s]+$")


def parse_currency(raw: Optional[str]) -> Optional[Decimal]:
    """Convertir texto monetario común a ``Decimal``.

    Admite entradas como ``5000``, ``$ 5.000``, ``1.234,50`` y
    ``1,234.50``. Los separadores se interpretan por posición: cuando hay
    punto y coma, el último de ambos es el separador decimal; cuando hay uno
    solo, tres dígitos a la derecha se consideran agrupación de miles.
    """
    if raw is None:
        return None

    value = _CURRENCY_PREFIX_RE.sub("", str(raw)).strip()
    if not value or "-" in value or not _ALLOWED_RE.fullmatch(value):
        return None

    value = re.sub(r"\s+", "", value)
    if not value:
        return None

    decimal_separator: Optional[str] = None
    if "." in value and "," in value:
        decimal_separator = "." if value.rfind(".") > value.rfind(",") else ","
    elif "." in value or "," in value:
        separator = "." if "." in value else ","
        parts = value.split(separator)
        if len(parts) == 2 and 0 < len(parts[1]) <= 2:
            decimal_separator = separator

    if decimal_separator is None:
        normalized = value.replace(".", "").replace(",", "")
    else:
        grouping_separator = "," if decimal_separator == "." else "."
        normalized = value.replace(grouping_separator, "")
        if normalized.count(decimal_separator) != 1:
            return None
        normalized = normalized.replace(decimal_separator, ".")

    try:
        amount = Decimal(normalized)
    except (InvalidOperation, ValueError):
        return None

    if not amount.is_finite() or amount < 0:
        return None
    return amount


def format_cop(value: Decimal) -> str:
    """Presentar un valor con agrupación colombiana y símbolo de pesos."""
    amount = Decimal(value)
    if amount == amount.to_integral_value():
        whole = f"{int(amount):,}".replace(",", ".")
        return f"${whole}"

    quantized = amount.quantize(Decimal("0.01"))
    whole_text, decimal_text = f"{quantized:.2f}".split(".")
    whole = f"{int(whole_text):,}".replace(",", ".")
    return f"${whole},{decimal_text}"
