"""Política de ranking para resultados de búsqueda."""
from __future__ import annotations

import json
from typing import Dict, Optional

from consulta_productos.config.paths import get_ranking_policy_path


class RankingPolicy:
    """Pesos de puntuación para diferentes tipos de coincidencia.

    Los pesos se cargan desde ranking_policy.json.
    Matching literal > synonym > use_case > fuzzy.
    """

    def __init__(self, policy_path: Optional[str] = None) -> None:
        self._weights: Dict[str, float] = {}
        self._penalties: Dict[str, float] = {}
        path = policy_path or str(get_ranking_policy_path())
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            for key, val in raw.items():
                if key == "penalties":
                    for pk, pv in val.items():
                        self._penalties[pk] = float(pv)
                else:
                    self._weights[key] = float(val)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise ValueError(f"No se pudo cargar la política de ranking: {e}") from e

    @property
    def code_exact(self) -> float:
        return self._weights.get("code_exact", 1000.0)

    @property
    def reference_exact(self) -> float:
        return self._weights.get("reference_exact", 950.0)

    @property
    def code_prefix(self) -> float:
        return self._weights.get("code_prefix", 880.0)

    @property
    def reference_prefix(self) -> float:
        return self._weights.get("reference_prefix", 850.0)

    @property
    def name_exact(self) -> float:
        return self._weights.get("name_exact", 800.0)

    @property
    def name_prefix(self) -> float:
        return self._weights.get("name_prefix", 750.0)

    @property
    def full_phrase_in_name(self) -> float:
        return self._weights.get("full_phrase_in_name", 700.0)

    @property
    def all_terms_in_name(self) -> float:
        return self._weights.get("all_terms_in_name", 600.0)

    @property
    def name_and_category(self) -> float:
        return self._weights.get("name_and_category", 500.0)

    @property
    def name_and_supplier(self) -> float:
        return self._weights.get("name_and_supplier", 450.0)

    @property
    def literal_synonym(self) -> float:
        return self._weights.get("literal_synonym", 350.0)

    @property
    def use_case_expansion(self) -> float:
        return self._weights.get("use_case_expansion", 300.0)

    @property
    def fuzzy_min(self) -> float:
        return self._weights.get("fuzzy_match_min", 200.0)

    @property
    def fuzzy_max(self) -> float:
        return self._weights.get("fuzzy_match_max", 299.0)

    def penalty(self, name: str) -> float:
        return self._penalties.get(name, 0.0)
