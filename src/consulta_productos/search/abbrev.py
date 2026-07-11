"""Expansión de abreviaturas seguras."""
from __future__ import annotations

import json
from typing import Dict, FrozenSet, Optional, Tuple

from consulta_productos.config.paths import get_abbreviations_path
from consulta_productos.search.normalization import normalize


class AbbreviationExpander:
    """Expande abreviaturas conocidas a su forma completa.

    Solo expande abreviaturas globales (seguras en todo contexto).
    Las abreviaturas sensibles al contexto no se expanden automáticamente.
    """

    def __init__(self, abbrev_path: Optional[str] = None) -> None:
        self._global: Dict[str, str] = {}
        path = abbrev_path or str(get_abbreviations_path())
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            for abbr, expansion in raw.get("global", {}).items():
                self._global[normalize(abbr)] = normalize(expansion)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise ValueError(f"No se pudieron cargar abreviaturas: {e}") from e

    def expand(self, token: str) -> str:
        """Expandir un token si es abreviatura conocida. Caso insensitivo."""
        key = normalize(token)
        return self._global.get(key, token)

    def expand_all(
        self, tokens: Tuple[str, ...], protected: FrozenSet[int]
    ) -> Tuple[str, ...]:
        """Expandir tokens no protegidos."""
        result = []
        for i, token in enumerate(tokens):
            if i in protected:
                result.append(token)
            else:
                result.append(self.expand(token))
        return tuple(result)
