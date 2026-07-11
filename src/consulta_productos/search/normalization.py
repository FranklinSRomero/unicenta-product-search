"""Normalización de texto para búsqueda."""
from __future__ import annotations

import re
import unicodedata
from typing import Optional

# Caracteres permitidos en texto normalizado
_KEEP_CHARS = re.compile(r"[^a-z0-9\s\-_/]", re.UNICODE)
_MULTI_SPACE = re.compile(r"\s+")


def normalize(text: Optional[str]) -> str:
    """Normalizar texto para búsqueda.

    1. Convierte a minúsculas.
    2. Elimina tildes y diacríticos.
    3. Elimina caracteres no alfanuméricos (excepto -, _, / y espacios).
    4. Colapsa espacios múltiples.
    5. Elimina espacios al inicio/final.
    """
    if not text:
        return ""

    text = unicodedata.normalize("NFKD", text.lower())
    text = text.encode("ascii", "ignore").decode("ascii")
    text = _KEEP_CHARS.sub(" ", text)
    text = _MULTI_SPACE.sub(" ", text)
    return text.strip()


def normalize_identifier(text: Optional[str]) -> str:
    """Normalizar un identificador (código, referencia) conservando su estructura.

    - Minúsculas.
    - Sin espacios extra.
    - Sin tildes.
    """
    if not text:
        return ""

    text = unicodedata.normalize("NFKD", text.strip())
    text = text.encode("ascii", "ignore").decode("ascii")
    return text.lower()
