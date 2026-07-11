"""Filtro de stopwords para búsqueda."""
from __future__ import annotations

import json
from typing import FrozenSet, List, Optional, Tuple

from consulta_productos.config.paths import get_stopwords_path
from consulta_productos.search.normalization import normalize


class StopwordFilter:
    """Filtra palabras vacías (stopwords) de consultas de búsqueda.

    Separa stopwords generales de términos de bajo peso del catálogo.
    Los términos 'nunca dropear' (ej: "ref") se conservan en búsqueda por identificador.
    """

    def __init__(self, stopwords_path: Optional[str] = None) -> None:
        self._stopwords: FrozenSet[str] = frozenset()
        self._low_weight: FrozenSet[str] = frozenset()
        self._never_drop: FrozenSet[str] = frozenset()
        path = stopwords_path or str(get_stopwords_path())
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            self._stopwords = frozenset(
                normalize(w) for w in raw.get("search_stopwords", []) if w
            )
            self._low_weight = frozenset(
                normalize(w) for w in raw.get("low_weight_catalog_terms", []) if w
            )
            self._never_drop = frozenset(
                normalize(w) for w in raw.get("never_drop_from_identifier_search", []) if w
            )
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise ValueError(f"No se pudieron cargar stopwords: {e}") from e

    def filter_tokens(self, tokens: Tuple[str, ...], is_identifier_query: bool = False) -> Tuple[str, ...]:
        """Filtrar stopwords de una lista de tokens."""
        result: List[str] = []
        for token in tokens:
            if token in self._stopwords:
                if is_identifier_query and token in self._never_drop:
                    result.append(token)
                continue
            result.append(token)
        return tuple(result)
