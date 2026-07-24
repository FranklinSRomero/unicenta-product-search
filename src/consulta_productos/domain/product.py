"""Dominio - Producto."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional, Tuple


@dataclass(frozen=True)
class Product:
    """Producto inmutable del catálogo."""

    id: str
    reference: str
    code: str
    codetype: Optional[str]
    name: str
    price_sell: Decimal
    category_id: str
    category_name: str
    supplier_id: Optional[str]
    supplier_name: str
    uom_id: Optional[str]
    uom_name: str
    stock_total: Decimal
    is_service: bool
    is_scale: bool
    is_composite: bool
    texttip: str
    memo_date: Optional[datetime]
    search_text: str
    name_tokens: Tuple[str, ...]
    search_tokens: Tuple[str, ...]
    price_buy: Decimal = Decimal("0")
    is_bundle: bool = False
    bundle_component_count: int = 0

    @property
    def stock_state(self) -> str:
        """Estado de stock para faceta."""
        if self.stock_total > 0:
            return "POSITIVO"
        if self.stock_total < 0:
            return "NEGATIVO"
        return "CERO"

    @property
    def product_type_label(self) -> str:
        """Etiqueta de tipo de producto."""
        if self.is_bundle:
            return "Combo"
        if self.is_service:
            return "Servicio"
        if self.is_composite:
            return "Compuesto"
        if self.is_scale:
            return "Peso"
        return "Producto"
