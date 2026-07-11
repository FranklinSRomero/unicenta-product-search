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


def extract_important_tokens(tokens: Tuple[str, ...], min_length: int = 2) -> Tuple[str, ...]:
    """Filtrar tokens muy cortos o numéricos puros."""
    return tuple(t for t in tokens if len(t) >= min_length and not t.isdigit())
