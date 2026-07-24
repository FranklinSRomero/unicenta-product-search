"""Modelos de búsqueda y filtros."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import FrozenSet, Optional, Tuple


class SortMode(Enum):
    RELEVANCE = "relevance"
    NAME = "name"
    CODE = "code"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    STOCK_ASC = "stock_asc"
    STOCK_DESC = "stock_desc"


class StockState(Enum):
    POSITIVE = "positive"
    ZERO = "zero"
    NEGATIVE = "negative"


@dataclass(frozen=True)
class PriceRange:
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None


class PriceField(Enum):
    """Campo monetario sobre el cual se aplica la comparación."""

    SELL = "sell"
    BUY = "buy"


class PriceOperator(Enum):
    """Operadores disponibles para el filtro monetario."""

    LESS_THAN = "lt"
    LESS_THAN_OR_EQUAL = "lte"
    EQUAL = "eq"
    GREATER_THAN_OR_EQUAL = "gte"
    GREATER_THAN = "gt"


@dataclass(frozen=True)
class PriceFilter:
    """Comparación exacta sobre precio de compra o de venta."""

    field: PriceField
    operator: PriceOperator
    value: Decimal


@dataclass(frozen=True)
class FilterState:
    """Estado de filtros aplicados."""

    categories: FrozenSet[str] = field(default_factory=frozenset)
    suppliers: FrozenSet[str] = field(default_factory=frozenset)
    stock_states: FrozenSet[StockState] = field(default_factory=frozenset)
    price_range: Optional[PriceRange] = None
    price_filter: Optional[PriceFilter] = None
    uoms: FrozenSet[str] = field(default_factory=frozenset)
    product_types: FrozenSet[str] = field(default_factory=frozenset)

    def is_empty(self) -> bool:
        return not any(
            [
                self.categories,
                self.suppliers,
                self.stock_states,
                self.price_range,
                self.price_filter,
                self.uoms,
                self.product_types,
            ]
        )


@dataclass(frozen=True)
class SearchRequest:
    """Solicitud de búsqueda."""

    session_id: str
    request_version: int
    catalog_version: int
    query: str
    filters: FilterState
    sort_mode: SortMode = SortMode.RELEVANCE
    max_results: int = 500


@dataclass(frozen=True)
class SearchResult:
    """Resultado de búsqueda."""

    session_id: str
    request_version: int
    catalog_version: int
    product_indices: Tuple[int, ...]
    total_count: int
    facets: Tuple["Facet", ...]
    suggestions: Tuple["Suggestion", ...]
    elapsed_ms: float


@dataclass(frozen=True)
class FacetValue:
    """Valor de una faceta con conteo."""

    key: str
    label: str
    count: int
    selected: bool


@dataclass(frozen=True)
class Facet:
    """Faceta con valores."""

    id: str
    label: str
    values: Tuple[FacetValue, ...]
    multi_select: bool = True


@dataclass(frozen=True)
class Suggestion:
    """Sugerencia de búsqueda."""

    text: str
    type: str  # query, category, supplier, product, recent
    count: int = 0
    highlight_start: int = 0
    highlight_end: int = 0
