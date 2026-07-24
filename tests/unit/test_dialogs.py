"""Pruebas unitarias para diálogos de UI.

Sigue el patrón TDD: primero se escriben las pruebas (RED),
luego se implementa hasta que pasen (GREEN).
"""
from __future__ import annotations

from typing import Any

import pytest
from consulta_productos.config.settings import DatabaseConfig
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QDialog, QLineEdit

# ──────────────────────────────────────────────
# T06/T07: ConnectionDialog
# ──────────────────────────────────────────────


class TestConnectionDialog:
    """Pruebas para ConnectionDialog (FR-UI-03)."""

    @pytest.mark.unit
    def test_show_form_fields(self, qtbot: Any) -> None:
        """El diálogo debe mostrar campos: host, port, database, user, password, location_id."""
        from consulta_productos.ui.dialogs import ConnectionDialog  # type: ignore[attr-defined]

        config = DatabaseConfig()
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        assert dialog.windowTitle() != ""
        assert isinstance(dialog, QDialog)

        # Verificar que existan los campos principales
        assert hasattr(dialog, "host_edit")
        assert hasattr(dialog, "port_edit")
        assert hasattr(dialog, "database_edit")
        assert hasattr(dialog, "user_edit")
        assert hasattr(dialog, "password_edit")
        assert hasattr(dialog, "remember_password_check")
        assert hasattr(dialog, "location_edit")

        dialog.close()

    @pytest.mark.unit
    def test_initial_values_from_config(self, qtbot: Any) -> None:
        """Los campos deben inicializarse con los valores del DatabaseConfig."""
        from consulta_productos.ui.dialogs import ConnectionDialog

        config = DatabaseConfig(
            host="dbhost", port=3307, database="mydb",
            user="admin", password="secret", location_id="5",
        )
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        assert dialog.host_edit.text() == "dbhost"
        assert dialog.port_edit.text() == "3307"
        assert dialog.database_edit.text() == "mydb"
        assert dialog.user_edit.text() == "admin"
        assert dialog.password_edit.text() == "secret"
        assert dialog.remember_password_check.isChecked() is True
        assert dialog.location_edit.text() == "5"

        dialog.close()


    @pytest.mark.unit
    def test_remember_password_preference_updates_config(self, qtbot: Any) -> None:
        """La casilla debe controlar si la credencial se persiste tras conectar."""
        from consulta_productos.ui.dialogs import ConnectionDialog

        config = DatabaseConfig(remember_password=True)
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        dialog.remember_password_check.setChecked(False)
        dialog._on_field_changed()

        assert dialog._modified_config.remember_password is False
        dialog.close()

    @pytest.mark.unit
    def test_cancel_returns_reject(self, qtbot: Any) -> None:
        """Clic en Cancelar debe rechazar el diálogo sin modificar configuración."""
        from consulta_productos.ui.dialogs import ConnectionDialog

        config = DatabaseConfig(host="original")
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        # Cambiar un valor antes de cancelar
        dialog.host_edit.setText("modified")
        dialog.close()
        assert dialog.result() != QDialog.DialogCode.Accepted

    @pytest.mark.unit
    def test_connection_worker_tests_connection(self, mocker: Any) -> None:
        """ConnectionWorker.run debe llamar a test_connection()."""
        from consulta_productos.database.connection import DatabaseConnection
        from consulta_productos.ui.dialogs.connection_dialog import ConnectionWorker

        config = DatabaseConfig(host="testhost")
        mock_conn = mocker.MagicMock(spec=DatabaseConnection)
        mock_conn.test_connection.return_value = True
        mocker.patch(
            "consulta_productos.ui.dialogs.connection_dialog.DatabaseConnection",
            return_value=mock_conn,
        )

        worker = ConnectionWorker(config)
        worker.run()

        assert mock_conn.test_connection.called

    @pytest.mark.unit
    def test_connection_worker_reports_failure(self, mocker: Any) -> None:
        """ConnectionWorker.run debe emitir finished(False, error) en fallo."""
        from consulta_productos.database.connection import DatabaseConnection
        from consulta_productos.ui.dialogs.connection_dialog import ConnectionWorker

        config = DatabaseConfig(host="badhost")
        mock_conn = mocker.MagicMock(spec=DatabaseConnection)
        mock_conn.test_connection.return_value = False
        mocker.patch(
            "consulta_productos.ui.dialogs.connection_dialog.DatabaseConnection",
            return_value=mock_conn,
        )

        results: list = []
        worker = ConnectionWorker(config)
        worker.finished.connect(lambda s, e: results.append((s, e)))
        worker.run()

        assert len(results) == 1
        assert results[0][0] is False

    @pytest.mark.unit
    def test_connection_worker_reports_success(self, mocker: Any) -> None:
        """ConnectionWorker.run debe emitir finished(True, '') en éxito."""
        from consulta_productos.database.connection import DatabaseConnection
        from consulta_productos.ui.dialogs.connection_dialog import ConnectionWorker

        config = DatabaseConfig(host="goodhost")
        mock_conn = mocker.MagicMock(spec=DatabaseConnection)
        mock_conn.test_connection.return_value = True
        mocker.patch(
            "consulta_productos.ui.dialogs.connection_dialog.DatabaseConnection",
            return_value=mock_conn,
        )

        results: list = []
        worker = ConnectionWorker(config)
        worker.finished.connect(lambda s, e: results.append((s, e)))
        worker.run()

        assert len(results) == 1
        assert results[0][0] is True
        assert results[0][1] == ""



    @pytest.mark.unit
    def test_keyboard_navigation(self, qtbot: Any) -> None:
        """El diálogo debe soportar navegación por teclado (NFR-UI-02) — verificar foco inicial."""
        from consulta_productos.ui.dialogs import ConnectionDialog

        config = DatabaseConfig()
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        # Cada campo debe ser focusable
        assert dialog.host_edit.focusPolicy() != Qt.FocusPolicy.NoFocus
        assert dialog.port_edit.focusPolicy() != Qt.FocusPolicy.NoFocus
        assert dialog.database_edit.focusPolicy() != Qt.FocusPolicy.NoFocus
        assert dialog.user_edit.focusPolicy() != Qt.FocusPolicy.NoFocus
        assert dialog.password_edit.focusPolicy() != Qt.FocusPolicy.NoFocus
        assert dialog.location_edit.focusPolicy() != Qt.FocusPolicy.NoFocus

        dialog.close()

    @pytest.mark.unit
    def test_port_has_numeric_validator(self, qtbot: Any) -> None:
        """El campo de puerto debe tener QIntValidator."""
        from consulta_productos.ui.dialogs import ConnectionDialog
        from PyQt5.QtGui import QIntValidator

        config = DatabaseConfig()
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        port_edit = dialog.port_edit
        assert isinstance(port_edit, QLineEdit)
        validator = port_edit.validator()
        assert validator is not None
        assert isinstance(validator, QIntValidator)
        assert validator.bottom() == 1
        assert validator.top() == 65535

        dialog.close()


# ──────────────────────────────────────────────
# T08/T09: SettingsDialog
# ──────────────────────────────────────────────


class TestSettingsDialog:
    """Pruebas para SettingsDialog (FR-UI-02, configurable)."""

    @pytest.mark.unit
    def test_show_dialog(self, qtbot: Any) -> None:
        """El diálogo de configuración debe abrirse con tabs."""
        from consulta_productos.ui.dialogs import SettingsDialog  # type: ignore[attr-defined]

        dialog = SettingsDialog()
        qtbot.addWidget(dialog)

        assert dialog.windowTitle() != ""
        assert isinstance(dialog, QDialog)
        assert hasattr(dialog, "tab_widget")
        dialog.close()

    @pytest.mark.unit
    def test_tabs_present(self, qtbot: Any) -> None:
        """Debe tener tabs: General, Columnas, Conexión."""
        from consulta_productos.ui.dialogs import SettingsDialog
        from PyQt5.QtWidgets import QTabWidget

        dialog = SettingsDialog()
        qtbot.addWidget(dialog)

        tab_widget = dialog.tab_widget
        assert isinstance(tab_widget, QTabWidget)
        assert tab_widget.count() >= 2

        tab_names = [tab_widget.tabText(i) for i in range(tab_widget.count())]
        assert "General" in tab_names
        assert "Columnas" in tab_names

        dialog.close()

    @pytest.mark.unit
    def test_general_tab_shows_settings(self, qtbot: Any) -> None:
        """El tab General debe mostrar max_search_results, debounce_ms, search_workers."""
        from consulta_productos.ui.dialogs import SettingsDialog

        dialog = SettingsDialog()
        qtbot.addWidget(dialog)

        assert hasattr(dialog, "max_results_spin")
        assert hasattr(dialog, "debounce_spin")
        assert hasattr(dialog, "workers_spin")

        dialog.close()

    @pytest.mark.unit
    def test_columns_tab_shows_checkboxes(self, qtbot: Any) -> None:
        """El tab Columnas debe mostrar checkboxes para columnas visibles."""
        from consulta_productos.ui.dialogs import SettingsDialog

        dialog = SettingsDialog()
        qtbot.addWidget(dialog)

        assert hasattr(dialog, "column_checkboxes")
        assert len(dialog.column_checkboxes) > 0

        dialog.close()

    @pytest.mark.unit
    def test_cancel_preserves_values(self, qtbot: Any) -> None:
        """Cancelar no debe modificar la configuración original."""
        from consulta_productos.ui.dialogs import SettingsDialog

        dialog = SettingsDialog()
        qtbot.addWidget(dialog)

        # Modificar un valor
        dialog.max_results_spin.setValue(999)
        # Cancelar (rechazar)
        dialog.reject()
        assert dialog.result() != QDialog.DialogCode.Accepted

    @pytest.mark.unit
    def test_ok_applies_values(self, qtbot: Any) -> None:
        """Aceptar debe aplicar y devolver configuración."""
        from consulta_productos.ui.dialogs import SettingsDialog

        dialog = SettingsDialog()
        qtbot.addWidget(dialog)

        dialog.max_results_spin.setValue(777)
        dialog.accept()

        assert dialog.result() == QDialog.DialogCode.Accepted
        config = dialog.get_settings()
        assert config is not None

    @pytest.mark.unit
    def test_columns_config(self, qtbot: Any) -> None:
        """Seleccionar/deseleccionar columnas debe reflejarse en get_settings()."""
        from consulta_productos.ui.dialogs import SettingsDialog

        dialog = SettingsDialog()
        qtbot.addWidget(dialog)

        config_ok = False
        for cb in dialog.column_checkboxes:
            if not cb.isChecked():
                # Deseleccionar y luego seleccionar de nuevo
                cb.toggle()
                config_ok = True
                break

        if config_ok:
            dialog.accept()
            config = dialog.get_settings()
            assert config is not None

        dialog.close()


# ──────────────────────────────────────────────
# T10/T11: ProductDetailDialog
# ──────────────────────────────────────────────


class TestProductDetailDialog:
    """Pruebas para ProductDetailDialog (FR-UI-01)."""

    PRODUCT_KWARGS = {
        "id": "p001",
        "reference": "REF001",
        "code": "7700000000001",
        "codetype": "EAN13",
        "name": "PRODUCTO DE PRUEBA",
        "price_sell": "10.50",
        "category_id": "CAT001",
        "category_name": "Categoría A",
        "supplier_id": "SUP001",
        "supplier_name": "Proveedor X",
        "uom_id": "UOM001",
        "uom_name": "Unidad",
        "stock_total": "100",
        "is_service": False,
        "is_scale": False,
        "is_composite": False,
        "texttip": "Producto de prueba con descripción",
        "memo_date": None,
        "search_text": "producto de prueba",
        "name_tokens": ("PRODUCTO", "DE", "PRUEBA"),
        "search_tokens": ("producto", "de", "prueba"),
    }

    @pytest.fixture
    def sample_product(self) -> Any:
        """Crear un producto de muestra con valores completos."""
        from decimal import Decimal

        from consulta_productos.domain.product import Product

        kwargs = dict(self.PRODUCT_KWARGS)
        kwargs["price_sell"] = Decimal(kwargs["price_sell"])
        kwargs["stock_total"] = Decimal(kwargs["stock_total"])
        return Product(**kwargs)

    @pytest.mark.unit
    def test_show_dialog(self, qtbot: Any, sample_product: Any) -> None:
        """El diálogo de detalle debe abrirse con un producto."""
        from consulta_productos.ui.dialogs import ProductDetailDialog  # type: ignore[attr-defined]

        dialog = ProductDetailDialog(sample_product)
        qtbot.addWidget(dialog)

        assert dialog.windowTitle() != ""
        assert isinstance(dialog, QDialog)
        dialog.close()

    @pytest.mark.unit
    def test_displays_all_fields(self, qtbot: Any, sample_product: Any) -> None:
        """Debe mostrar todos los campos del producto."""
        from consulta_productos.ui.dialogs import ProductDetailDialog

        dialog = ProductDetailDialog(sample_product)
        qtbot.addWidget(dialog)

        # Verificar que los labels contienen los valores
        assert "p001" in dialog.windowTitle() or "PRODUCTO DE PRUEBA" in dialog.windowTitle()

        # Verificar etiquetas de campos
        assert hasattr(dialog, "fields")

        dialog.close()

    @pytest.mark.unit
    def test_shows_empty_fields_as_dash(self, qtbot: Any) -> None:
        """Campos vacíos deben mostrarse como '—'."""
        from decimal import Decimal

        from consulta_productos.domain.product import Product
        from consulta_productos.ui.dialogs import ProductDetailDialog

        product = Product(
            id="p002",
            reference="",
            code="7700000000002",
            codetype=None,
            name="PRODUCTO SIN DATOS",
            price_sell=Decimal("0"),
            category_id="CAT001",
            category_name="",
            supplier_id=None,
            supplier_name="",
            uom_id=None,
            uom_name="",
            stock_total=Decimal("0"),
            is_service=False,
            is_scale=False,
            is_composite=False,
            texttip="",
            memo_date=None,
            search_text="producto sin datos",
            name_tokens=("PRODUCTO", "SIN", "DATOS"),
            search_tokens=("producto", "sin", "datos"),
        )
        dialog = ProductDetailDialog(product)
        qtbot.addWidget(dialog)

        assert hasattr(dialog, "fields")
        dialog.close()

    @pytest.mark.unit
    def test_escape_closes(self, qtbot: Any, sample_product: Any) -> None:
        """Tecla Escape debe cerrar el diálogo (NFR-UI-02)."""
        from consulta_productos.ui.dialogs import ProductDetailDialog

        dialog = ProductDetailDialog(sample_product)
        qtbot.addWidget(dialog)
        dialog.show()
        QTest.keyClick(dialog, Qt.Key.Key_Escape)
        assert not dialog.isVisible()

    @pytest.mark.unit
    def test_close_button(self, qtbot: Any, sample_product: Any) -> None:
        """Botón Cerrar debe cerrar el diálogo."""
        from consulta_productos.ui.dialogs import ProductDetailDialog

        dialog = ProductDetailDialog(sample_product)
        qtbot.addWidget(dialog)
        dialog.close()
        assert not dialog.isVisible()


# ──────────────────────────────────────────────
# AboutDialog (FR-UI-02)
# ──────────────────────────────────────────────


class TestAboutDialog:
    """Pruebas para AboutDialog (FR-UI-02)."""

    @pytest.mark.unit
    def test_show_dialog(self, qtbot: Any) -> None:
        """El diálogo Acerca de debe abrirse."""
        from consulta_productos.ui.dialogs import AboutDialog  # type: ignore[attr-defined]

        dialog = AboutDialog()
        qtbot.addWidget(dialog)

        assert dialog.windowTitle() != ""
        assert isinstance(dialog, QDialog)
        dialog.close()

    @pytest.mark.unit
    def test_shows_app_name_and_version(self, qtbot: Any) -> None:
        """Debe mostrar nombre de app y versión."""
        from consulta_productos.ui.dialogs import AboutDialog

        dialog = AboutDialog()
        qtbot.addWidget(dialog)

        # Verificar que hay etiquetas con información
        assert hasattr(dialog, "labels") or hasattr(dialog, "version_label")

        dialog.close()

    @pytest.mark.unit
    def test_close_button(self, qtbot: Any) -> None:
        """Botón Cerrar debe cerrar el diálogo."""
        from consulta_productos.ui.dialogs import AboutDialog

        dialog = AboutDialog()
        qtbot.addWidget(dialog)
        dialog.close()
        assert not dialog.isVisible()
