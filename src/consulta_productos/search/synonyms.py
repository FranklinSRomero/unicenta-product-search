"""Gestión de sinónimos empresariales."""
from __future__ import annotations

import json
from typing import Any, Dict, FrozenSet, List, Optional, Tuple

from consulta_productos.config.paths import get_synonyms_path
from consulta_productos.search.normalization import normalize


class SynonymEngine:
    """Motor de sinónimos para expansión de consultas.

    Los sinónimos se definen en resources/synonyms.json.
    Soporta dos formatos:
      - Nuevo: {"groups": [{"canonical": "...", "aliases": [...]}, ...]}
      - Legacy: {"word": ["syn1", "syn2", ...]}
    La expansión es bidireccional.
    """

    def __init__(self, synonyms_path: Optional[str] = None) -> None:
        self._synonyms: Dict[str, FrozenSet[str]] = {}

        path = synonyms_path or str(get_synonyms_path())
        try:
            with open(path, encoding="utf-8") as f:
                raw: Dict[str, Any] = json.load(f)
            self._build(raw)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise ValueError(f"No se pudieron cargar sinónimos desde {path}: {e}") from e

    def _build(self, raw: Dict[str, Any]) -> None:
        if "groups" in raw:
            self._build_groups(raw["groups"])
        else:
            self._build_flat(raw)

    def _build_groups(self, groups: List[Dict[str, Any]]) -> None:
        for group in groups:
            canonical = normalize(group.get("canonical", ""))
            aliases = [normalize(a) for a in group.get("aliases", [])]
            if not canonical:
                continue
            all_terms = [canonical] + aliases
            for term in all_terms:
                others = frozenset(a for a in all_terms if a != term)
                existing = set(self._synonyms.get(term, frozenset()))
                existing.update(others)
                self._synonyms[term] = frozenset(existing)

    def _build_flat(self, raw: Dict[str, List[str]]) -> None:
        for word, synonyms in raw.items():
            normalized_word = normalize(word)
            normalized_syns = tuple(normalize(s) for s in synonyms)
            existing = set(self._synonyms.get(normalized_word, frozenset()))
            existing.update(normalized_syns)
            self._synonyms[normalized_word] = frozenset(existing)
            for syn in normalized_syns:
                rev = set(self._synonyms.get(syn, frozenset()))
                rev.add(normalized_word)
                rev.update(s for s in normalized_syns if s != syn)
                self._synonyms[syn] = frozenset(rev)

    def expand(self, word: str) -> FrozenSet[str]:
        """Expandir una palabra a sus sinónimos."""
        normalized = normalize(word)
        result = self._synonyms.get(normalized)
        return result if result is not None else frozenset()

    def has_synonyms(self, word: str) -> bool:
        """Verificar si una palabra tiene sinónimos."""
        return normalize(word) in self._synonyms

    def expand_all(self, tokens: Tuple[str, ...]) -> FrozenSet[str]:
        """Expandir múltiples tokens a sus sinónimos."""
        result: set[str] = set()
        for token in tokens:
            result.update(self.expand(token))
        return frozenset(result)
