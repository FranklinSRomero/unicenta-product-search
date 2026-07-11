"""Corrección ortográfica mediante aliases aprobados."""
from __future__ import annotations

import json
from typing import Dict, FrozenSet, Optional, Tuple

from consulta_productos.config.paths import get_spelling_aliases_path
from consulta_productos.search.normalization import normalize


class SpellingAliasEngine:
    """Corrige errores ortográficos comunes observados en el catálogo.

    Solo aplica correcciones aprobadas y de alta confianza.
    NO debe aplicarse a tokens protegidos (identificadores, códigos, etc.).
    """

    def __init__(self, aliases_path: Optional[str] = None) -> None:
        self._aliases: Dict[str, str] = {}
        path = aliases_path or str(get_spelling_aliases_path())
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            for wrong, correct in raw.get("aliases", {}).items():
                self._aliases[normalize(wrong)] = normalize(correct)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise ValueError(f"No se pudieron cargar aliases ortográficos: {e}") from e

    def correct(self, token: str) -> str:
        """Corregir un token si tiene alias aprobado. Caso insensitivo."""
        key = normalize(token)
        return self._aliases.get(key, token)

    def correct_all(
        self, tokens: Tuple[str, ...], protected: FrozenSet[int]
    ) -> Tuple[str, ...]:
        """Corregir tokens no protegidos."""
        result = []
        for i, token in enumerate(tokens):
            if i in protected:
                result.append(token)
            else:
                result.append(self.correct(token))
        return tuple(result)
