"""Modelo de sesión de búsqueda."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Tuple

from consulta_productos.domain.search_query import FilterState, SearchRequest, SearchResult, SortMode


@dataclass
class SearchSession:
    """Una sesión de búsqueda con su estado e historial."""

    session_id: str
    created_at: datetime = field(default_factory=datetime.now)
    current_request: Optional[SearchRequest] = None
    current_result: Optional[SearchResult] = None
    history: Tuple[Tuple[SearchRequest, SearchResult], ...] = field(default_factory=tuple)
    filters: FilterState = field(default_factory=FilterState)
    sort_mode: SortMode = SortMode.RELEVANCE

    MAX_HISTORY: int = 50

    def push_history(self, request: SearchRequest, result: SearchResult) -> None:
        """Agregar entrada al historial, limitado a MAX_HISTORY."""
        entry = (request, result)
        new_history = self.history + (entry,)
        if len(new_history) > self.MAX_HISTORY:
            new_history = new_history[-self.MAX_HISTORY:]
        self.history = new_history
        self.current_request = request
        self.current_result = result
