"""Diálogo de configuración de la aplicación."""
from __future__ import annotations

from typing import Dict, List, Optional

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtWidgets import (
    QCheckBox,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from consulta_productos.config.settings import AppConfig
from consulta_productos.ui.dialogs.base_dialog import _BaseDialog

_SETTINGS_ORG = "Frank"
_SETTINGS_APP = "ConsultaProductos"

# Columnas disponibles en la tabla de productos
_COLUMNS_SPEC: Dict[str, str] = {
    "code": "Código",
    "name": "Nombre",
    "reference": "Referencia",
    "price_sell": "Precio",
    "stock_total": "Stock",
    "uom_name": "UOM",
    "category_name": "Categoría",
    "supplier_name": "Proveedor",
}


class SettingsDialog(_BaseDialog):
    """Diálogo modal de configuración con tabs.

    Tabs:
    - General: max_search_results, debounce_ms, search_workers
    - Columnas: checkboxes para columnas visibles en la tabla
    """

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._settings = QSettings(_SETTINGS_ORG, _SETTINGS_APP)
        self._config = config or AppConfig()
        self._applied_config: Optional[AppConfig] = None

        self.setWindowTitle("Configuración")
        self.setMinimumWidth(480)
        self.setMinimumHeight(380)
        self.setModal(True)

        self._setup_ui()
        self._load_settings()

    def _setup_ui(self) -> None:
        """Construir la interfaz con tabs."""
        self.tab_widget = QTabWidget()

        # Tab General
        self.tab_widget.addTab(self._build_general_tab(), "General")

        # Tab Columnas
        self.tab_widget.addTab(self._build_columns_tab(), "Columnas")

        # Botones
        button_box = self._setup_standard_buttons()
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        self._setup_layout(self.tab_widget, button_box)

    def _build_general_tab(self) -> QWidget:
        """Construir el tab de configuración general."""
        tab = QWidget()
        form = QFormLayout(tab)

        self.max_results_spin = QSpinBox()
        self.max_results_spin.setRange(10, 5000)
        self.max_results_spin.setSingleStep(10)
        self.max_results_spin.setValue(self._config.max_search_results)
        self.max_results_spin.setToolTip("Máximo de resultados por búsqueda")
        form.addRow("Máx. resultados:", self.max_results_spin)

        self.debounce_spin = QSpinBox()
        self.debounce_spin.setRange(50, 2000)
        self.debounce_spin.setSingleStep(50)
        self.debounce_spin.setSuffix(" ms")
        self.debounce_spin.setValue(self._config.debounce_ms)
        self.debounce_spin.setToolTip("Tiempo de espera antes de buscar (ms)")
        form.addRow("Debounce:", self.debounce_spin)

        self.workers_spin = QSpinBox()
        self.workers_spin.setRange(1, 8)
        self.workers_spin.setValue(self._config.search_workers)
        self.workers_spin.setToolTip("Hilos de búsqueda paralela")
        form.addRow("Trabajadores:", self.workers_spin)

        return tab

    def _build_columns_tab(self) -> QWidget:
        """Construir el tab de selección de columnas visibles."""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        group = QGroupBox("Columnas visibles")
        group_layout = QVBoxLayout()

        self.column_checkboxes: List[QCheckBox] = []
        for col_key, col_label in _COLUMNS_SPEC.items():
            cb = QCheckBox(col_label)
            cb.setChecked(col_key in self._config.visible_columns)
            self.column_checkboxes.append(cb)
            group_layout.addWidget(cb)

        group.setLayout(group_layout)

        scroll = QScrollArea()
        scroll.setWidget(group)
        scroll.setWidgetResizable(True)

        layout.addWidget(scroll)
        return tab

    def accept(self) -> None:
        """Aceptar y guardar configuración."""
        self._apply_ui_to_config()
        self._save_settings()
        self._applied_config = self._config
        super().accept()

    def _apply_ui_to_config(self) -> None:
        """Aplicar valores de UI a la configuración."""
        self._config.max_search_results = self.max_results_spin.value()
        self._config.debounce_ms = self.debounce_spin.value()
        self._config.search_workers = self.workers_spin.value()

        visible: List[str] = []
        for cb in self.column_checkboxes:
            col_key = self._get_key_for_label(cb.text())
            if cb.isChecked() and col_key is not None:
                visible.append(col_key)
        if visible:
            self._config.visible_columns = tuple(visible)

    def _get_key_for_label(self, label: str) -> Optional[str]:
        """Obtener clave de columna a partir de la etiqueta."""
        for key, lbl in _COLUMNS_SPEC.items():
            if lbl == label:
                return key
        return None

    def _load_settings(self) -> None:
        """Cargar configuración guardada desde QSettings."""
        stored_results = self._settings.value("general/max_search_results")
        if stored_results is not None:
            try:
                self.max_results_spin.setValue(int(stored_results))
            except (ValueError, TypeError):
                pass

        stored_debounce = self._settings.value("general/debounce_ms")
        if stored_debounce is not None:
            try:
                self.debounce_spin.setValue(int(stored_debounce))
            except (ValueError, TypeError):
                pass

        stored_workers = self._settings.value("general/search_workers")
        if stored_workers is not None:
            try:
                self.workers_spin.setValue(int(stored_workers))
            except (ValueError, TypeError):
                pass

        stored_columns = self._settings.value("columns/visible")
        if stored_columns is not None and isinstance(stored_columns, list):
            checked_keys = [str(c) for c in stored_columns]
            for cb in self.column_checkboxes:
                col_key = self._get_key_for_label(cb.text())
                cb.setChecked(col_key in checked_keys)

    def _save_settings(self) -> None:
        """Guardar configuración en QSettings."""
        self._settings.setValue("general/max_search_results", self._config.max_search_results)
        self._settings.setValue("general/debounce_ms", self._config.debounce_ms)
        self._settings.setValue("general/search_workers", self._config.search_workers)

        visible_keys = [
            self._get_key_for_label(cb.text())
            for cb in self.column_checkboxes
            if cb.isChecked()
        ]
        self._settings.setValue(
            "columns/visible",
            [k for k in visible_keys if k is not None],
        )

    def get_settings(self) -> Optional[AppConfig]:
        """Obtener la configuración aplicada (None si se canceló).

        Returns:
            AppConfig con los valores aplicados, o None si se rechazó.
        """
        return self._applied_config
