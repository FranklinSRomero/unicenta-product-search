"""Panel de facetas para filtrar resultados."""
from __future__ import annotations

from decimal import Decimal
from typing import Dict, FrozenSet, List, Optional, Tuple

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (
    QCheckBox,
    QFrame,
    QGroupBox,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from consulta_productos.domain.search_query import Facet, FilterState, PriceRange, StockState


class FacetPanel(QFrame):
    """Panel lateral con facetas para filtrar resultados."""

    filter_changed = pyqtSignal(FilterState)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("facetPanel")
        self.setMinimumWidth(240)
        self.setMaximumWidth(300)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)

        # Título
        title = QLabel("Filtros")
        title.setStyleSheet("font-size: 11pt; font-weight: 600; padding: 8px;")
        self._layout.addWidget(title)

        # Botón limpiar filtros
        self._clear_btn = QPushButton("Limpiar filtros")
        self._clear_btn.setVisible(False)
        self._clear_btn.clicked.connect(self._clear_filters)
        self._layout.addWidget(self._clear_btn)

        # Scroll area para facetas
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._facet_container = QWidget()
        self._facet_layout = QVBoxLayout(self._facet_container)
        self._facet_layout.setContentsMargins(8, 0, 8, 0)
        self._facet_layout.setSpacing(8)
        self._facet_layout.addStretch()
        scroll.setWidget(self._facet_container)
        self._layout.addWidget(scroll)

        # Grupos de facetas
        self._groups: Dict[str, _FacetGroupBox] = {}

        # Grupos fijos que siempre se muestran
        self._stock_group = _FacetGroupBox(
            facet_id="stock_state",
            label="Stock",
            multi_select=True,
        )
        self._stock_group.value_toggled.connect(self._on_facet_toggled)

        # Precio (rangos fijos)
        self._price_group = _FacetGroupBox(
            facet_id="price_range",
            label="Precio",
            multi_select=False,
        )
        self._price_group.value_toggled.connect(self._on_facet_toggled)

    def update_facets(self, facets: Tuple[Facet, ...]) -> None:
        """Actualizar facetas desde SearchResult."""
        for group_id in list(self._groups.keys()):
            if group_id in ("stock_state", "price_range"):
                continue
            group = self._groups.pop(group_id)
            self._facet_layout.removeWidget(group)
            group.deleteLater()

        for facet in facets:
            if facet.id == "stock_state":
                self._update_group(self._stock_group, facet)
            elif facet.id == "price_range":
                self._update_group(self._price_group, facet)
            else:
                group = _FacetGroupBox(
                    facet_id=facet.id,
                    label=facet.label,
                    multi_select=facet.multi_select,
                )
                group.value_toggled.connect(self._on_facet_toggled)
                self._groups[facet.id] = group
                self._facet_layout.insertWidget(
                    self._facet_layout.count() - 1, group,
                )
                self._update_group(group, facet)

        # Siempre mostrar stock y precio
        stock_widget = self._facet_layout.indexOf(self._stock_group)
        if stock_widget < 0:
            self._facet_layout.insertWidget(
                self._facet_layout.count() - 1, self._stock_group,
            )
        price_widget = self._facet_layout.indexOf(self._price_group)
        if price_widget < 0:
            self._facet_layout.insertWidget(
                self._facet_layout.count() - 1, self._price_group,
            )

    def _update_group(self, group: _FacetGroupBox, facet: Facet) -> None:
        """Actualizar valores de un grupo de faceta."""
        selected = [v.key for v in facet.values if v.selected]
        group.set_values(
            [(v.key, v.label, v.count) for v in facet.values],
            selected,
        )

    def current_filter(self) -> FilterState:
        """Construir FilterState desde selección actual."""
        categories: FrozenSet[str] = frozenset()
        suppliers: FrozenSet[str] = frozenset()
        stock_states: FrozenSet[StockState] = frozenset()
        price_range: Optional[PriceRange] = None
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

        stock_selected = self._stock_group.selected_values()
        if stock_selected:
            states = set()
            for s in stock_selected:
                try:
                    states.add(StockState(s))
                except ValueError:
                    pass
            stock_states = frozenset(states)

        price_selected = self._price_group.selected_values()
        if price_selected:
            price_range_key = price_selected[0]
            price_range = self._parse_price_range(price_range_key)

        return FilterState(
            categories=categories,
            suppliers=suppliers,
            stock_states=stock_states,
            price_range=price_range,
            uoms=uoms,
            product_types=product_types,
        )

    @staticmethod
    def _parse_price_range(key: str) -> Optional[PriceRange]:
        if key == "0":
            return PriceRange(min_price=Decimal(0), max_price=Decimal(0))
        if "-" in key:
            parts = key.split("-")
            return PriceRange(
                min_price=Decimal(str(parts[0])) if parts[0] else None,
                max_price=Decimal(str(parts[1])) if parts[1] else None,
            )
        return None

    def _on_facet_toggled(self) -> None:
        """Emitir filtro actualizado."""
        self._clear_btn.setVisible(not self.current_filter().is_empty())
        self.filter_changed.emit(self.current_filter())

    def _clear_filters(self) -> None:
        """Limpiar todos los filtros."""
        for group in self._groups.values():
            group.clear_selection()
        self._stock_group.clear_selection()
        self._price_group.clear_selection()
        self._on_facet_toggled()


class _FacetGroupBox(QGroupBox):
    """Grupo de faceta con checkboxes."""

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
        """Establecer valores de faceta."""
        # Limpiar checkboxes existentes
        for cb in self._checkboxes.values():
            self._layout.removeWidget(cb)
            cb.deleteLater()
        self._checkboxes.clear()

        for key, label, count in values:
            cb = QCheckBox(f"{label} ({count})")
            cb.setChecked(key in selected)
            cb.toggled.connect(self._on_toggled)
            self._checkboxes[key] = cb
            self._layout.addWidget(cb)

    def selected_values(self) -> List[str]:
        return [k for k, cb in self._checkboxes.items() if cb.isChecked()]

    def clear_selection(self) -> None:
        for cb in self._checkboxes.values():
            cb.setChecked(False)

    def _on_toggled(self, _checked: bool) -> None:
        if not self._multi_select:
            sender = self.sender()
            for _, cb in self._checkboxes.items():
                if cb is not sender:
                    cb.setChecked(False)
        self.value_toggled.emit()
