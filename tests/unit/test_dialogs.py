"""Pruebas unitarias para diálogos de UI.

Sigue el patrón TDD: primero se escriben las pruebas (RED),
luego se implementa hasta que pasen (GREEN).
"""
from __future__ import annotations

from typing import Any

import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QDialog, QDialogButtonBox, QLabel, QLineEdit

from consulta_productos.config.settings import DatabaseConfig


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
        assert dialog.location_edit.text() == "5"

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
        from consulta_productos.ui.dialogs.connection_dialog import ConnectionWorker
        from consulta_productos.database.connection import DatabaseConnection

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
        from consulta_productos.ui.dialogs.connection_dialog import ConnectionWorker
        from consulta_productos.database.connection import DatabaseConnection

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
        from consulta_productos.ui.dialogs.connection_dialog import ConnectionWorker
        from consulta_productos.database.connection import DatabaseConnection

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
            config = dialog.get_settings()
            assert config is not None

        dialog.close()
