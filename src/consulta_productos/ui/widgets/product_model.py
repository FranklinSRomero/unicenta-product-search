"""Modelo de tabla para productos."""
from __future__ import annotations

from typing import Any, List, Optional, Tuple

from PyQt5.QtCore import QAbstractTableModel, QModelIndex, Qt
from PyQt5.QtWidgets import QWidget

from consulta_productos.domain.money import format_cop
from consulta_productos.domain.product import Product
from consulta_productos.domain.product_sort import ProductSortState, sort_products

_ASCENDING_ORDER = getattr(Qt, "AscendingOrder")  # noqa: B009
_DESCENDING_ORDER = getattr(Qt, "DescendingOrder")  # noqa: B009
_DISPLAY_ROLE = getattr(Qt, "DisplayRole")  # noqa: B009


class ProductTableModel(QAbstractTableModel):
    """Modelo tabular de solo lectura para el catálogo."""

    COLUMNS: Tuple[Tuple[str, int], ...] = (
        ("Código", 100),
        ("Referencia", 100),
        ("Nombre", 280),
        ("Precio venta", 105),
        ("Precio compra", 110),
        ("Stock", 80),
        ("UOM", 80),
        ("Tipo", 85),
        ("Categoría", 140),
        ("Proveedor", 140),
    )
    COLUMN_KEYS: Tuple[str, ...] = (
        "code",
        "reference",
        "name",
        "price_sell",
        "price_buy",
        "stock_total",
        "uom_name",
        "product_type",
        "category_name",
        "supplier_name",
    )

    COL_CODE = 0
    COL_REFERENCE = 1
    COL_NAME = 2
    COL_PRICE_SELL = 3
    COL_PRICE_BUY = 4
    COL_STOCK = 5
    COL_UOM = 6
    COL_PRODUCT_TYPE = 7
    COL_CATEGORY = 8
    COL_SUPPLIER = 9

    # Alias para código que todavía referencie la columna histórica.
    COL_PRICE = COL_PRICE_SELL

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._products: List[Product] = []
        self._sort_state = ProductSortState()

    def set_products(self, products: List[Product]) -> None:
        """Reemplazar datos conservando el orden elegido por el usuario."""
        self.beginResetModel()
        self._products = sort_products(products, self._sort_state)
        self.endResetModel()

    def sort(  # noqa: N802
        self,
        column: int,
        order: int = _ASCENDING_ORDER,
    ) -> None:
        """Ordenar por una columna usando valores reales, no texto formateado."""
        if not 0 <= column < len(self.COLUMN_KEYS):
            return

        self.beginResetModel()
        self._sort_state = ProductSortState(
            key=self.COLUMN_KEYS[column],
            descending=order == _DESCENDING_ORDER,
        )
        self._products = sort_products(self._products, self._sort_state)
        self.endResetModel()

    def product_at(self, row: int) -> Optional[Product]:
        if 0 <= row < len(self._products):
            return self._products[row]
        return None

    @property
    def products(self) -> List[Product]:
        return list(self._products)

    def rowCount(self, _parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return len(self._products)

    def columnCount(self, _parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return len(self.COLUMNS)

    def data(self, index: QModelIndex, role: int = _DISPLAY_ROLE) -> Any:  # noqa: N802
        if not index.isValid():
            return None

        product = self._products[index.row()]
        column = index.column()

        if role == _DISPLAY_ROLE:
            return self._format_column(product, column)
        if role == Qt.TextAlignmentRole:  # type: ignore[attr-defined]
            if column in (self.COL_PRICE_SELL, self.COL_PRICE_BUY, self.COL_STOCK):
                return Qt.AlignRight | Qt.AlignVCenter  # type: ignore[attr-defined]
            return Qt.AlignLeft | Qt.AlignVCenter  # type: ignore[attr-defined]
        if role == Qt.UserRole:  # type: ignore[attr-defined]
            return product
        return None

    def headerData(  # noqa: N802
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = _DISPLAY_ROLE,
    ) -> Any:
        if (
            orientation == Qt.Horizontal  # type: ignore[attr-defined]
            and role == _DISPLAY_ROLE
            and 0 <= section < len(self.COLUMNS)
        ):
            return self.COLUMNS[section][0]
        return None

    @classmethod
    def column_for_key(cls, key: str) -> Optional[int]:
        try:
            return cls.COLUMN_KEYS.index(key)
        except ValueError:
            return None

    @staticmethod
    def _format_column(product: Product, column: int) -> str:
        if column == ProductTableModel.COL_CODE:
            return product.code or ""
        if column == ProductTableModel.COL_REFERENCE:
            return product.reference
        if column == ProductTableModel.COL_NAME:
            return product.name
        if column == ProductTableModel.COL_PRICE_SELL:
            return format_cop(product.price_sell)
        if column == ProductTableModel.COL_PRICE_BUY:
            return format_cop(product.price_buy)
        if column == ProductTableModel.COL_STOCK:
            return str(product.stock_total)
        if column == ProductTableModel.COL_UOM:
            return product.uom_name
        if column == ProductTableModel.COL_PRODUCT_TYPE:
            return product.product_type_label
        if column == ProductTableModel.COL_CATEGORY:
            return product.category_name
        if column == ProductTableModel.COL_SUPPLIER:
            return product.supplier_name
        return ""
