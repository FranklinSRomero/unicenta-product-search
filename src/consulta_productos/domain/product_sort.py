"""Ordenamiento reutilizable de productos para la tabla de resultados."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Dict, Iterable, List, Union

from .product import Product

SortValue = Union[str, Decimal]
SortAccessor = Callable[[Product], SortValue]

_NUMERIC_KEYS = frozenset({"price_sell", "price_buy", "stock_total"})


def _normalized_text(value: str) -> str:
    """Normalizar texto para un orden alfabético predecible y sin acentos."""
    decomposed = unicodedata.normalize("NFKD", (value or "").casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


_SORT_ACCESSORS: Dict[str, SortAccessor] = {
    "code": lambda product: _normalized_text(product.code or ""),
    "reference": lambda product: _normalized_text(product.reference),
    "name": lambda product: _normalized_text(product.name),
    "price_sell": lambda product: product.price_sell,
    "price_buy": lambda product: product.price_buy,
    "stock_total": lambda product: product.stock_total,
    "uom_name": lambda product: _normalized_text(product.uom_name),
    "product_type": lambda product: _normalized_text(product.product_type_label),
    "category_name": lambda product: _normalized_text(product.category_name),
    "supplier_name": lambda product: _normalized_text(product.supplier_name),
}


@dataclass(frozen=True)
class ProductSortState:
    """Columna y dirección actualmente aplicadas a la tabla."""

    key: str = "name"
    descending: bool = False

    def next_for(self, key: str) -> "ProductSortState":
        """Calcular el estado resultante de hacer clic sobre una columna.

        Las columnas numéricas se abren de mayor a menor; las textuales, de
        A a Z. Un segundo clic sobre la misma columna invierte la dirección.
        """
        normalized_key = key if key in _SORT_ACCESSORS else "name"
        if normalized_key == self.key:
            return ProductSortState(
                key=normalized_key,
                descending=not self.descending,
            )
        return ProductSortState(
            key=normalized_key,
            descending=normalized_key in _NUMERIC_KEYS,
        )


def sort_products(
    products: Iterable[Product],
    state: ProductSortState,
) -> List[Product]:
    """Devolver una copia ordenada sin mutar la colección recibida."""
    key = state.key if state.key in _SORT_ACCESSORS else "name"
    accessor = _SORT_ACCESSORS[key]
    return sorted(products, key=accessor, reverse=state.descending)
