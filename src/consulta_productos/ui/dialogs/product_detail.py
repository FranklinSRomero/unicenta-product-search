"""Diálogo de detalle de producto."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QFormLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from consulta_productos.domain.product import Product
from consulta_productos.ui.dialogs.base_dialog import _BaseDialog


class ProductDetailDialog(_BaseDialog):
    """Diálogo modal de detalle de producto.

    Muestra todos los campos del producto en un formulario de solo lectura.
    Campos vacíos/nulos se muestran como '—'.
    """

    def __init__(
        self,
        product: Product,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._product = product
        self.fields: List[Tuple[str, QLabel]] = []

        self.setWindowTitle(f"Producto: {product.name}")
        self.setMinimumWidth(420)
        self.setModal(True)

        self._setup_ui()

    def _setup_ui(self) -> None:
        """Construir la interfaz del diálogo."""
        # Título
        title = QLabel(self._product.name)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setWordWrap(True)

        # Formulario con campos
        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.setLabelAlignment(
            Qt.AlignRight | Qt.AlignVCenter,  # type: ignore[attr-defined]
        )

        fields_spec: List[Tuple[str, str]] = [
            ("ID:", self._format_value(self._product.id)),
            ("Código:", self._format_value(self._product.code)),
            ("Referencia:", self._format_value(self._product.reference)),
            ("Categoría:", self._format_value(self._product.category_name)),
            ("Proveedor:", self._format_value(self._product.supplier_name)),
            ("Precio Venta:", self._format_decimal(self._product.price_sell)),
            ("Stock:", self._format_decimal(self._product.stock_total)),
            ("UOM:", self._format_value(self._product.uom_name)),
            ("Tipo:", self._product.product_type_label),
            ("Notas:", self._format_value(self._product.texttip)),
            ("Fecha Memo:", self._format_datetime(self._product.memo_date)),
        ]

        for label, value in fields_spec:
            value_label = QLabel(value)
            value_label.setTextInteractionFlags(
                Qt.TextSelectableByMouse,  # type: ignore[attr-defined]
            )
            value_label.setWordWrap(True)
            form.addRow(label, value_label)
            self.fields.append((label, value_label))

        # Área de scroll
        scroll = QScrollArea()
        scroll.setWidget(form_widget)
        scroll.setWidgetResizable(True)

        # Botón cerrar
        close_btn = QPushButton("Cerrar")
        close_btn.clicked.connect(self._on_close)

        # Layout
        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addSpacing(8)
        layout.addWidget(scroll, 1)
        layout.addSpacing(8)
        layout.addWidget(close_btn, alignment=Qt.AlignRight)  # type: ignore[attr-defined]
        self.setLayout(layout)

    def _on_close(self) -> None:
        """Cerrar el diálogo."""
        self.close()

    @staticmethod
    def _format_value(value: Optional[str]) -> str:
        """Formatear un valor opcional."""
        if value is None or value == "":
            return "—"
        return value

    @staticmethod
    def _format_decimal(value: Optional[Decimal]) -> str:
        """Formatear un valor decimal opcional."""
        if value is None:
            return "—"
        # Mostrar enteros sin decimales
        if value == value.to_integral_value():
            return str(int(value))
        return f"{value:.2f}"

    @staticmethod
    def _format_datetime(value: Optional[datetime]) -> str:
        """Formatear una fecha opcional."""
        if value is None:
            return "—"
        return value.strftime("%d/%m/%Y %H:%M")
