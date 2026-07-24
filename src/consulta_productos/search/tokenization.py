"""Tokenización y extracción de prefijos para búsqueda."""
from __future__ import annotations

from typing import FrozenSet, Tuple

from consulta_productos.search.normalization import normalize


def tokenize(text: str) -> Tuple[str, ...]:
    """Dividir texto normalizado en tokens.

    Separa por espacios y elimina tokens vacíos.
    """
    return tuple(text.split())


def build_prefixes(token: str, min_length: int = 2) -> FrozenSet[str]:
    """Generar todos los prefijos válidos de un token."""
    if len(token) < min_length:
        return frozenset()
    return frozenset(token[:i] for i in range(min_length, len(token) + 1))


def tokenize_query(query: str) -> Tuple[str, ...]:
    """Normalizar y tokenizar una consulta de usuario."""
    normalized = normalize(query)
    return tokenize(normalized)


def extract_important_tokens(
    tokens: Tuple[str, ...],
    min_length: int = 2,
    keep_numeric: bool = False,
) -> Tuple[str, ...]:
    """Filtrar tokens poco útiles sin descartar identificadores numéricos.

    Los números se omiten en búsquedas textuales generales para evitar ruido,
    pero deben conservarse cuando la consulta completa representa un código o
    una referencia de producto.
    """
    return tuple(
        token
        for token in tokens
        if len(token) >= min_length and (keep_numeric or not token.isdigit())
    )
