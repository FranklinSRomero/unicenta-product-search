"""Protección de identificadores en consultas."""
from __future__ import annotations

import json
import re
from typing import FrozenSet, List, Optional, Tuple

from consulta_productos.config.paths import get_protected_patterns_path


class PatternDef:
    __slots__ = ("pattern_id", "regex", "action", "compiled")

    def __init__(self, pattern_id: str, regex: str, action: str) -> None:
        self.pattern_id = pattern_id
        self.regex = regex
        self.action = action
        self.compiled = re.compile(regex)


class ProtectedPatternMatcher:
    """Detecta tokens que deben protegerse de corrección ortográfica/expansión."""

    def __init__(self, patterns_path: Optional[str] = None) -> None:
        self._patterns: List[PatternDef] = []
        path = patterns_path or str(get_protected_patterns_path())
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            for p in raw.get("patterns", []):
                self._patterns.append(PatternDef(
                    pattern_id=p["id"],
                    regex=p["regex"],
                    action=p["action"],
                ))
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
            raise ValueError(f"No se pudieron cargar patrones protegidos: {e}") from e

    def protect_tokens(self, tokens: Tuple[str, ...]) -> FrozenSet[int]:
        """Devuelve índices de tokens que coinciden con patrones protegidos.

        Estos tokens NO deben modificarse por aliases ortográficos ni abreviaturas.
        """
        protected: List[int] = []
        for i, token in enumerate(tokens):
            for p in self._patterns:
                if p.compiled.match(token):
                    protected.append(i)
                    break
        return frozenset(protected)

    def is_code_or_ref_query(self, query: str) -> bool:
        """Determina si la consulta completa parece un código o referencia."""
        stripped = query.strip()
        # EAN o código numérico largo
        if re.match(r"^\d{8,14}$", stripped):
            return True
        # Referencia alfanumérica
        if re.match(r"^(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z0-9][a-zA-Z0-9._/-]{2,}$", stripped):
            return True
        return False
