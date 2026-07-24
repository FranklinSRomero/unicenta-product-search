"""Vista de resultados de búsqueda en tabla."""
from __future__ import annotations

from typing import List, Optional

from PyQt5.QtCore import QModelIndex, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QWidget,
)

from consulta_productos.domain.product import Product
from consulta_productos.ui.widgets.product_model import ProductTableModel

_STOCK_COLORS = {
    "POSITIVO": QColor("#2e7d32"),
    "NEGATIVO": QColor("#c62828"),
    "CERO": QColor("#757575"),
}
_SELECTED_STATE = getattr(QStyle, "State_Selected")  # noqa: B009


class ProductDelegate(QStyledItemDelegate):
    """Delegate para personalizar el renderizado de productos."""

    def paint(
        self,
        painter: Optional[QPainter],
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> None:
        if painter is None:
            return
        product: Optional[Product] = index.data(Qt.UserRole)  # type: ignore[attr-defined]
        if product is not None and index.column() == ProductTableModel.COL_STOCK:
            painter.save()
            color = _STOCK_COLORS.get(product.stock_state, QColor("#212121"))
            palette = option.palette
            if option.state & _SELECTED_STATE:
                painter.fillRect(option.rect, palette.highlight())
            else:
                painter.fillRect(option.rect, palette.base())
            painter.setPen(color)
            font = painter.font()
            font.setBold(True)
            painter.setFont(font)
            text = str(product.stock_total)
            painter.drawText(option.rect, Qt.AlignRight | Qt.AlignVCenter, text)  # type: ignore[attr-defined]
            painter.restore()
        else:
            super().paint(painter, option, index)


class ResultTableView(QTableView):
    """Tabla de resultados de búsqueda."""

    product_activated = pyqtSignal(Product)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._model = ProductTableModel(self)
        self.setModel(self._model)
        self.setItemDelegate(ProductDelegate(self))

        # Configuración visual
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        vh = self.verticalHeader()
        if vh is not None:
            vh.setVisible(False)
        self.setShowGrid(False)
        self.setSortingEnabled(False)

        # Cabeceras
        header = self.horizontalHeader()
        if header is not None:
            header.setStretchLastSection(True)
            header.setSectionsClickable(True)
            for col in range(len(ProductTableModel.COLUMNS)):
                header.resizeSection(col, ProductTableModel.COLUMNS[col][1])

        # Conexiones
        self.doubleClicked.connect(self._on_double_clicked)

    def set_products(self, products: List[Product]) -> None:
        """Reemplazar los productos mostrados."""
        self._model.set_products(products)
        self.resizeRowsToContents()

    def product_at(self, row: int) -> Optional[Product]:
        return self._model.product_at(row)

    @property
    def products(self) -> List[Product]:
        return self._model.products

    # --- Internos ---

    def _on_double_clicked(self, index: QModelIndex) -> None:
        product = self._model.product_at(index.row())
        if product is not None:
            self.product_activated.emit(product)
