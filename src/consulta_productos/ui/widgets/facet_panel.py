"""Panel de facetas para filtrar resultados."""
from __future__ import annotations

from typing import Dict, FrozenSet, List, Optional, Tuple

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from consulta_productos.domain.money import parse_currency
from consulta_productos.domain.search_query import (
    Facet,
    FilterState,
    PriceField,
    PriceFilter,
    PriceOperator,
    StockState,
)


class FacetPanel(QFrame):
    """Panel lateral con facetas para filtrar resultados."""

    filter_changed = pyqtSignal(FilterState)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("facetPanel")
        self.setMinimumWidth(240)
        self.setMaximumWidth(320)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)

        title = QLabel("Filtros")
        title.setStyleSheet("font-size: 11pt; font-weight: 600; padding: 8px;")
        self._layout.addWidget(title)

        self._clear_btn = QPushButton("Limpiar filtros")
        self._clear_btn.setVisible(False)
        self._clear_btn.clicked.connect(self._clear_filters)
        self._layout.addWidget(self._clear_btn)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        self._facet_container = QWidget()
        self._facet_layout = QVBoxLayout(self._facet_container)
        self._facet_layout.setContentsMargins(8, 0, 8, 0)
        self._facet_layout.setSpacing(8)
        self._facet_layout.addStretch()
        scroll.setWidget(self._facet_container)
        self._layout.addWidget(scroll)

        self._groups: Dict[str, _FacetGroupBox] = {}

        self._stock_group = _FacetGroupBox(
            facet_id="stock_state",
            label="Stock",
            multi_select=True,
        )
        self._stock_group.value_toggled.connect(self._on_filter_input_changed)

        self._price_filter = _PriceFilterWidget()
        self._price_filter.value_changed.connect(self._on_filter_input_changed)

        self._insert_fixed_groups()

    def _insert_fixed_groups(self) -> None:
        if self._facet_layout.indexOf(self._stock_group) < 0:
            self._facet_layout.insertWidget(
                self._facet_layout.count() - 1, self._stock_group,
            )
        if self._facet_layout.indexOf(self._price_filter) < 0:
            self._facet_layout.insertWidget(
                self._facet_layout.count() - 1, self._price_filter,
            )

    def update_facets(self, facets: Tuple[Facet, ...]) -> None:
        """Actualizar facetas sin perder filtros activos ante cero resultados."""
        received_ids = set()
        stock_received = False

        for facet in facets:
            if facet.id == "stock_state":
                stock_received = True
                self._update_group(self._stock_group, facet)
                continue

            received_ids.add(facet.id)
            group = self._groups.get(facet.id)
            if group is None:
                group = _FacetGroupBox(
                    facet_id=facet.id,
                    label=facet.label,
                    multi_select=facet.multi_select,
                )
                group.value_toggled.connect(self._on_filter_input_changed)
                self._groups[facet.id] = group
                self._facet_layout.insertWidget(
                    self._facet_layout.count() - 1, group,
                )
            self._update_group(group, facet)

        # Los grupos sin valores desaparecen solo cuando no contienen una
        # selección activa. Así un filtro que produzca cero resultados puede
        # seguir viéndose y limpiándose desde la interfaz.
        for group_id in list(self._groups.keys()):
            if group_id in received_ids:
                continue
            group = self._groups[group_id]
            if group.selected_values():
                continue
            self._groups.pop(group_id)
            self._facet_layout.removeWidget(group)
            group.deleteLater()

        if not stock_received and not self._stock_group.selected_values():
            self._stock_group.set_values([], [])
        self._insert_fixed_groups()

    @staticmethod
    def _update_group(group: "_FacetGroupBox", facet: Facet) -> None:
        selected = [value.key for value in facet.values if value.selected]
        group.set_values(
            [(value.key, value.label, value.count) for value in facet.values],
            selected,
        )

    def current_filter(self) -> FilterState:
        """Construir el estado de filtros desde la interfaz."""
        categories: FrozenSet[str] = frozenset()
        suppliers: FrozenSet[str] = frozenset()
        uoms: FrozenSet[str] = frozenset()
        product_types: FrozenSet[str] = frozenset()

        for group_id, group in self._groups.items():
            selected = group.selected_values()
            if not selected:
                continue
            if group_id == "category":
                categories = frozenset(selected)
            elif group_id == "supplier":
                suppliers = frozenset(selected)
            elif group_id == "uom":
                uoms = frozenset(selected)
            elif group_id == "product_type":
                product_types = frozenset(selected)

        states = set()
        for raw_state in self._stock_group.selected_values():
            try:
                states.add(StockState(raw_state))
            except ValueError:
                continue

        return FilterState(
            categories=categories,
            suppliers=suppliers,
            stock_states=frozenset(states),
            price_filter=self._price_filter.current_filter(),
            uoms=uoms,
            product_types=product_types,
        )

    def _on_filter_input_changed(self) -> None:
        current = self.current_filter()
        self._clear_btn.setVisible(
            not current.is_empty() or self._price_filter.has_input()
        )
        self.filter_changed.emit(current)

    def _clear_filters(self) -> None:
        for group in self._groups.values():
            group.clear_selection()
        self._stock_group.clear_selection()
        self._price_filter.clear_filter()
        self._on_filter_input_changed()


class _PriceFilterWidget(QGroupBox):
    """Comparador de precio de compra o venta con entrada monetaria libre."""

    value_changed = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__("Precio", parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 16, 8, 8)
        layout.setSpacing(5)

        self._field = QComboBox()
        self._field.addItem("Precio de venta", PriceField.SELL.value)
        self._field.addItem("Precio de compra", PriceField.BUY.value)
        layout.addWidget(self._field)

        comparison = QHBoxLayout()
        self._operator = QComboBox()
        self._operator.addItem("Menor que", PriceOperator.LESS_THAN.value)
        self._operator.addItem("Menor o igual", PriceOperator.LESS_THAN_OR_EQUAL.value)
        self._operator.addItem("Igual a", PriceOperator.EQUAL.value)
        self._operator.addItem("Mayor o igual", PriceOperator.GREATER_THAN_OR_EQUAL.value)
        self._operator.addItem("Mayor que", PriceOperator.GREATER_THAN.value)
        comparison.addWidget(self._operator, 1)

        self._value = QLineEdit()
        self._value.setPlaceholderText("Ej. $ 25.000")
        self._value.setToolTip(
            "Puede escribir 25000, $25.000 o 25.000,50. "
            "La comparación se realiza contra el valor numérico guardado en la base de datos."
        )
        comparison.addWidget(self._value, 1)
        layout.addLayout(comparison)

        self._error = QLabel("Ingrese un valor monetario válido y no negativo")
        self._error.setStyleSheet("color: #b71c1c; font-size: 8pt;")
        self._error.setWordWrap(True)
        self._error.setVisible(False)
        layout.addWidget(self._error)

        self._field.currentIndexChanged.connect(self._emit_if_ready)
        self._operator.currentIndexChanged.connect(self._emit_if_ready)
        self._value.editingFinished.connect(self._emit_if_ready)
        self._value.returnPressed.connect(self._emit_if_ready)
        self._value.textChanged.connect(self._validate)

    def current_filter(self) -> Optional[PriceFilter]:
        amount = parse_currency(self._value.text())
        if amount is None:
            return None
        try:
            field = PriceField(str(self._field.currentData()))
            operator = PriceOperator(str(self._operator.currentData()))
        except ValueError:
            return None
        return PriceFilter(field=field, operator=operator, value=amount)

    def has_input(self) -> bool:
        return bool(self._value.text().strip())

    def clear_filter(self) -> None:
        self._field.setCurrentIndex(0)
        self._operator.setCurrentIndex(0)
        self._value.clear()
        self._validate()

    def _validate(self) -> None:
        invalid = self.has_input() and parse_currency(self._value.text()) is None
        self._error.setVisible(invalid)
        self._value.setStyleSheet("border: 1px solid #b71c1c;" if invalid else "")

    def _emit_if_ready(self) -> None:
        self._validate()
        self.value_changed.emit()


class _FacetGroupBox(QGroupBox):
    """Grupo de faceta con casillas de selección."""

    value_toggled = pyqtSignal()

    def __init__(
        self,
        facet_id: str,
        label: str,
        multi_select: bool = True,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(label, parent)
        self._facet_id = facet_id
        self._multi_select = multi_select
        self._checkboxes: Dict[str, QCheckBox] = {}
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(8, 16, 8, 8)
        self._layout.setSpacing(2)

    @property
    def facet_id(self) -> str:
        return self._facet_id

    def set_values(
        self,
        values: List[Tuple[str, str, int]],
        selected: List[str],
    ) -> None:
        for checkbox in self._checkboxes.values():
            self._layout.removeWidget(checkbox)
            checkbox.deleteLater()
        self._checkboxes.clear()

        for key, label, count in values:
            checkbox = QCheckBox(f"{label} ({count})")
            checkbox.setChecked(key in selected)
            checkbox.toggled.connect(self._on_toggled)
            self._checkboxes[key] = checkbox
            self._layout.addWidget(checkbox)

        self.setVisible(bool(values) or bool(selected))

    def selected_values(self) -> List[str]:
        return [
            key for key, checkbox in self._checkboxes.items()
            if checkbox.isChecked()
        ]

    def clear_selection(self) -> None:
        for checkbox in self._checkboxes.values():
            checkbox.setChecked(False)

    def _on_toggled(self, _checked: bool) -> None:
        if not self._multi_select:
            sender = self.sender()
            for checkbox in self._checkboxes.values():
                if checkbox is not sender:
                    checkbox.setChecked(False)
        self.value_toggled.emit()
