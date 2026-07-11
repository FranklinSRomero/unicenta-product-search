"""Motor de casos de uso - expansión por intención."""
from __future__ import annotations

import json
from typing import Dict, List, Optional, Tuple

from consulta_productos.config.paths import get_use_cases_path
from consulta_productos.search.normalization import normalize


class UseCase:
    __slots__ = ("intent", "phrases", "expand_to", "weight")

    def __init__(self, intent: str, phrases: List[str], expand_to: List[str], weight: float) -> None:
        self.intent = intent
        self.phrases = tuple(normalize(p) for p in phrases)
        self.expand_to = tuple(normalize(t) for t in expand_to)
        self.weight = weight


class UseCaseEngine:
    """Expande consultas por intención de uso cuando la búsqueda literal no da resultados.

    Solo se activa como fallback. Los pesos son menores que coincidencias literales.
    """

    def __init__(self, use_cases_path: Optional[str] = None) -> None:
        self._use_cases: Tuple[UseCase, ...] = ()
        self._phrase_to_use_case: Dict[str, int] = {}
        path = use_cases_path or str(get_use_cases_path())
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            cases: List[UseCase] = []
            for i, uc in enumerate(raw.get("use_cases", [])):
                case = UseCase(
                    intent=uc["intent"],
                    phrases=uc["phrases"],
                    expand_to=uc["expand_to"],
                    weight=uc.get("weight", 0.5),
                )
                cases.append(case)
                for phrase in case.phrases:
                    if phrase not in self._phrase_to_use_case:
                        self._phrase_to_use_case[phrase] = i
            self._use_cases = tuple(cases)
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
            raise ValueError(f"No se pudieron cargar casos de uso: {e}") from e

    def match_query(self, query: str) -> Optional[UseCase]:
        """Buscar si la consulta normalizada coincide con alguna frase de uso."""
        nq = normalize(query)
        idx = self._phrase_to_use_case.get(nq)
        if idx is not None:
            return self._use_cases[idx]

        # También buscar coincidencia parcial (contiene la frase)
        for case in self._use_cases:
            for phrase in case.phrases:
                if phrase in nq:
                    return case
        return None

    def expand(self, query: str) -> Tuple[str, ...]:
        """Expandir consulta a términos de caso de uso si coincide."""
        match = self.match_query(query)
        if match is None:
            return ()
        expanded: List[str] = []
        for t in match.expand_to:
            for subtoken in t.split():
                if subtoken not in expanded:
                    expanded.append(subtoken)
        return tuple(expanded)
