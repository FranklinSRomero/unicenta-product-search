"""Modelo de tabla para productos."""
from __future__ import annotations

from typing import Any, List, Optional, Tuple

from PyQt5.QtCore import QAbstractTableModel, QModelIndex, Qt
from PyQt5.QtWidgets import QWidget

from consulta_productos.domain.product import Product

_DISPLAY_ROLE = getattr(Qt, "DisplayRole")  # noqa: B009


class ProductTableModel(QAbstractTableModel):
    """Modelo de tabla para mostrar lista de Productos.

    Columnas: #, Código, Referencia, Nombre, Precio, Stock, UOM, Categoría, Proveedor.
    """

    COLUMNS: Tuple[Tuple[str, int], ...] = (
        ("Código", 100),
        ("Nombre", 320),
        ("Precio", 90),
        ("Stock", 80),
        ("UOM", 60),
        ("Categoría", 140),
        ("Proveedor", 140),
    )

    COL_CODE = 0
    COL_NAME = 1
    COL_PRICE = 2
    COL_STOCK = 3
    COL_UOM = 4
    COL_CATEGORY = 5
    COL_SUPPLIER = 6

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._products: List[Product] = []

    def set_products(self, products: List[Product]) -> None:
        """Reemplazar todos los productos."""
        self.beginResetModel()
        self._products = list(products)
        self.endResetModel()

    def product_at(self, row: int) -> Optional[Product]:
        """Obtener producto en la fila dada."""
        if 0 <= row < len(self._products):
            return self._products[row]
        return None

    @property
    def products(self) -> List[Product]:
        return list(self._products)

    # --- QAbstractTableModel ---

    def rowCount(self, _parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return len(self._products)

    def columnCount(self, _parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return len(self.COLUMNS)

    def data(self, index: QModelIndex, role: int = _DISPLAY_ROLE) -> Any:  # noqa: N802
        if not index.isValid():
            return None

        product = self._products[index.row()]
        col = index.column()

        if role == _DISPLAY_ROLE:
            return self._format_column(product, col)
        if role == Qt.TextAlignmentRole:  # type: ignore[attr-defined]
            if col in (self.COL_PRICE, self.COL_STOCK):
                return Qt.AlignRight | Qt.AlignVCenter  # type: ignore[attr-defined]
            return Qt.AlignLeft | Qt.AlignVCenter  # type: ignore[attr-defined]
        if role == Qt.UserRole:  # type: ignore[attr-defined]
            return product
        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = _DISPLAY_ROLE) -> Any:  # noqa: N802
        if orientation == Qt.Horizontal and role == _DISPLAY_ROLE and 0 <= section < len(self.COLUMNS):  # type: ignore[attr-defined]
            return self.COLUMNS[section][0]
        return None

    # --- Internos ---

    @staticmethod
    def _format_column(product: Product, col: int) -> str:
        if col == 0:
            return product.code or product.reference or ""
        if col == 1:
            return product.name
        if col == 2:
            return f"${product.price_sell:,.2f}"
        if col == 3:
            return str(product.stock_total)
        if col == 4:
            return product.uom_name
        if col == 5:
            return product.category_name
        if col == 6:
            return product.supplier_name
        return ""
