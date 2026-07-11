"""Dominio - Catálogo inmutable."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, FrozenSet, List, Mapping, Optional, Tuple

from .product import Product


@dataclass(frozen=True)
class CatalogSnapshot:
    """Snapshot inmutable del catálogo con índices de búsqueda."""

    version: int
    loaded_at: datetime
    products: Tuple[Product, ...]
    products_by_id: Mapping[str, int]
    products_by_code: Mapping[str, int]
    products_by_reference: Mapping[str, int]
    token_index: Mapping[str, FrozenSet[int]]
    category_index: Mapping[str, FrozenSet[int]]
    supplier_index: Mapping[str, FrozenSet[int]]
    uom_index: Mapping[str, FrozenSet[int]]
    stock_index: Mapping[str, FrozenSet[int]]  # POSITIVO, CERO, NEGATIVO
    price_ranges: Mapping[str, FrozenSet[int]]  # rangos de precio
    vocabulary: FrozenSet[str]

    def get_product(self, index: int) -> Optional[Product]:
        """Obtener producto por índice."""
        if 0 <= index < len(self.products):
            return self.products[index]
        return None

    def get_product_by_id(self, product_id: str) -> Optional[Product]:
        """Obtener producto por ID."""
        idx = self.products_by_id.get(product_id)
        if idx is not None:
            return self.products[idx]
        return None

    def get_products_by_indices(self, indices: FrozenSet[int]) -> Tuple[Product, ...]:
        """Obtener múltiples productos por índices."""
        return tuple(self.products[i] for i in indices if 0 <= i < len(self.products))

    @property
    def count(self) -> int:
        return len(self.products)


class CatalogBuilder:
    """Constructor de CatalogSnapshot desde lista de productos."""

    def __init__(self, version: int) -> None:
        self.version = version
        self._products: List[Product] = []
        self._by_id: Dict[str, int] = {}
        self._by_code: Dict[str, int] = {}
        self._by_reference: Dict[str, int] = {}
        self._token_index: Dict[str, set[int]] = defaultdict(set)
        self._category_index: Dict[str, set[int]] = defaultdict(set)
        self._supplier_index: Dict[str, set[int]] = defaultdict(set)
        self._uom_index: Dict[str, set[int]] = defaultdict(set)
        self._stock_index: Dict[str, set[int]] = defaultdict(set)
        self._price_ranges: Dict[str, set[int]] = defaultdict(set)
        self._vocabulary: set[str] = set()

    def add_product(self, product: Product) -> None:
        """Agregar producto y actualizar índices."""
        idx = len(self._products)
        self._products.append(product)

        # Índices exactos
        self._by_id[product.id] = idx
        if product.code:
            self._by_code[product.code.lower()] = idx
        if product.reference:
            self._by_reference[product.reference.lower()] = idx

        # Índice de tokens (búsqueda textual)
        for token in product.search_tokens:
            self._token_index[token].add(idx)
            self._vocabulary.add(token)

        # Facetas
        self._category_index[product.category_id].add(idx)
        if product.supplier_id:
            self._supplier_index[product.supplier_id].add(idx)
        if product.uom_id:
            self._uom_index[product.uom_id].add(idx)

        # Stock
        self._stock_index[product.stock_state].add(idx)

        # Rangos de precio
        price = float(product.price_sell)
        if price == 0:
            price_range = "0"
        elif price < 10:
            price_range = "0-10"
        elif price < 50:
            price_range = "10-50"
        elif price < 100:
            price_range = "50-100"
        elif price < 500:
            price_range = "100-500"
        elif price < 1000:
            price_range = "500-1000"
        else:
            price_range = "1000+"
        self._price_ranges[price_range].add(idx)

    def build(self) -> CatalogSnapshot:
        """Construir snapshot inmutable."""
        return CatalogSnapshot(
            version=self.version,
            loaded_at=datetime.now(),
            products=tuple(self._products),
            products_by_id=self._by_id,
            products_by_code=self._by_code,
            products_by_reference=self._by_reference,
            token_index={k: frozenset(v) for k, v in self._token_index.items()},
            category_index={k: frozenset(v) for k, v in self._category_index.items()},
            supplier_index={k: frozenset(v) for k, v in self._supplier_index.items()},
            uom_index={k: frozenset(v) for k, v in self._uom_index.items()},
            stock_index={k: frozenset(v) for k, v in self._stock_index.items()},
            price_ranges={k: frozenset(v) for k, v in self._price_ranges.items()},
            vocabulary=frozenset(self._vocabulary),
        )
