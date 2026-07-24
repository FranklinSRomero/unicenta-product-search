"""Diálogo de detalle de producto."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Tuple

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from consulta_productos.domain.money import format_cop
from consulta_productos.domain.product import Product
from consulta_productos.ui.dialogs.base_dialog import _BaseDialog


class ProductDetailDialog(_BaseDialog):
    """Diálogo modal de detalle de producto."""

    def __init__(
        self,
        product: Product,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._product = product
        self.fields: List[Tuple[str, QLabel]] = []
        self._purchase_price_label = QLabel("••••••")

        self.setWindowTitle(f"Producto: {product.name}")
        self.setMinimumWidth(460)

        self._setup_ui()

    def _setup_ui(self) -> None:
        title = QLabel(self._product.name)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setWordWrap(True)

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
            ("Precio de venta:", format_cop(self._product.price_sell)),
            ("Stock:", self._format_decimal(self._product.stock_total)),
            ("UOM:", self._format_value(self._product.uom_name)),
            ("Tipo:", self._product.product_type_label),
        ]

        if self._product.is_bundle:
            fields_spec.append(
                ("Componentes del combo:", str(self._product.bundle_component_count))
            )

        fields_spec.extend([
            ("Notas:", self._format_value(self._product.texttip)),
            ("Fecha Memo:", self._format_datetime(self._product.memo_date)),
        ])

        for label, value in fields_spec:
            value_label = self._make_value_label(value)
            form.addRow(label, value_label)
            self.fields.append((label, value_label))
            if label == "Precio de venta:":
                self._add_purchase_price_row(form)

        scroll = QScrollArea()
        scroll.setWidget(form_widget)
        scroll.setWidgetResizable(True)

        close_btn = QPushButton("Cerrar")
        close_btn.clicked.connect(self._on_close)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addSpacing(8)
        layout.addWidget(scroll, 1)
        layout.addSpacing(8)
        layout.addWidget(close_btn, alignment=Qt.AlignRight)  # type: ignore[attr-defined]

    def _add_purchase_price_row(self, form: QFormLayout) -> None:
        purchase_row = QWidget()
        purchase_layout = QHBoxLayout(purchase_row)
        purchase_layout.setContentsMargins(0, 0, 0, 0)
        self._purchase_price_label.setTextInteractionFlags(
            Qt.TextSelectableByMouse,  # type: ignore[attr-defined]
        )
        purchase_layout.addWidget(self._purchase_price_label, 1)

        purchase_toggle = QToolButton()
        purchase_toggle.setText("👁")
        purchase_toggle.setCheckable(True)
        purchase_toggle.setToolTip("Mostrar precio de compra")
        purchase_toggle.toggled.connect(
            lambda visible: self._toggle_purchase_price(visible, purchase_toggle)
        )
        purchase_layout.addWidget(purchase_toggle)
        form.addRow("Precio de compra:", purchase_row)
        self.fields.append(("Precio de compra:", self._purchase_price_label))

    @staticmethod
    def _make_value_label(value: str) -> QLabel:
        label = QLabel(value)
        label.setTextInteractionFlags(
            Qt.TextSelectableByMouse,  # type: ignore[attr-defined]
        )
        label.setWordWrap(True)
        return label

    def _toggle_purchase_price(self, visible: bool, button: QToolButton) -> None:
        self._purchase_price_label.setText(
            format_cop(self._product.price_buy) if visible else "••••••"
        )
        button.setToolTip(
            "Ocultar precio de compra" if visible else "Mostrar precio de compra"
        )

    def _on_close(self) -> None:
        self.close()

    @staticmethod
    def _format_value(value: Optional[str]) -> str:
        if value is None or value == "":
            return "—"
        return value

    @staticmethod
    def _format_decimal(value: Optional[Decimal]) -> str:
        if value is None:
            return "—"
        if value == value.to_integral_value():
            return str(int(value))
        return f"{value:.2f}"

    @staticmethod
    def _format_datetime(value: Optional[datetime]) -> str:
        if value is None:
            return "—"
        return value.strftime("%d/%m/%Y %H:%M")
