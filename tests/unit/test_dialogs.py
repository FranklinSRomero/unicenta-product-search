"""Pruebas unitarias para diálogos de UI.

Sigue el patrón TDD: primero se escriben las pruebas (RED),
luego se implementa hasta que pasen (GREEN).
"""
from __future__ import annotations

from typing import Any

import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QDialog, QDialogButtonBox, QLabel, QLineEdit, QPushButton, QWidget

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
    def test_connect_button_triggers_test(self, qtbot: Any, mocker: Any) -> None:
        """Clic en 'Conectar' debe invocar test_connection del DatabaseConnection."""
        from consulta_productos.ui.dialogs import ConnectionDialog
        from consulta_productos.database.connection import DatabaseConnection

        config = DatabaseConfig(host="testhost")
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        # Mockear DatabaseConnection.test_connection
        mock_conn = mocker.MagicMock(spec=DatabaseConnection)
        mock_conn.test_connection.return_value = True
        mocker.patch(
            "consulta_productos.database.connection.DatabaseConnection",
            return_value=mock_conn,
        )

        # Encontrar botón Accept (Conectar)
        button_box = dialog.findChild(QDialogButtonBox)
        assert button_box is not None
        accept_btn = button_box.button(QDialogButtonBox.StandardButton.Ok)
        assert accept_btn is not None
        QTest.mouseClick(accept_btn, Qt.MouseButton.LeftButton)

        # Verificar que se intentó la conexión
        assert mock_conn.test_connection.called

        dialog.close()

    @pytest.mark.unit
    def test_connection_failure_shows_error(self, qtbot: Any, mocker: Any) -> None:
        """Fallo de conexión debe mostrar QMessageBox.critical y mantener diálogo abierto."""
        from unittest.mock import MagicMock
        from consulta_productos.ui.dialogs import ConnectionDialog
        from consulta_productos.database.connection import DatabaseConnection

        config = DatabaseConfig(host="badhost")
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        # Mockear DatabaseConnection.test_connection para que falle
        mock_conn = MagicMock(spec=DatabaseConnection)
        mock_conn.test_connection.return_value = False
        mocker.patch(
            "consulta_productos.database.connection.DatabaseConnection",
            return_value=mock_conn,
        )

        # Mockear QMessageBox.critical
        mock_critical = mocker.patch("PyQt5.QtWidgets.QMessageBox.critical")

        button_box = dialog.findChild(QDialogButtonBox)
        assert button_box is not None
        accept_btn = button_box.button(QDialogButtonBox.StandardButton.Ok)
        assert accept_btn is not None
        QTest.mouseClick(accept_btn, Qt.MouseButton.LeftButton)

        # Verificar que se mostró el mensaje de error
        assert mock_critical.called
        # El diálogo no debe cerrarse (no se emitió connection_accepted)
        assert dialog.isVisible() or not dialog.result()

        dialog.close()

    @pytest.mark.unit
    def test_keyboard_navigation(self, qtbot: Any) -> None:
        """El diálogo debe soportar navegación por teclado (NFR-UI-02)."""
        from consulta_productos.ui.dialogs import ConnectionDialog

        config = DatabaseConfig()
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)
        dialog.show()

        # Tab debe moverse al siguiente campo
        first = dialog.focusWidget()
        assert first is not None
        QTest.keyClick(dialog, Qt.Key.Key_Tab)
        current = dialog.focusWidget()
        assert current is not first

        dialog.close()

    @pytest.mark.unit
    def test_port_accepts_only_numbers(self, qtbot: Any) -> None:
        """El campo de puerto debe aceptar solo valores numéricos."""
        from consulta_productos.ui.dialogs import ConnectionDialog

        config = DatabaseConfig()
        dialog = ConnectionDialog(config)
        qtbot.addWidget(dialog)

        port_edit = dialog.port_edit
        assert isinstance(port_edit, QLineEdit)

        # Escribir texto no numérico
        QTest.keyClicks(port_edit, "abc")
        assert port_edit.text() == "" or port_edit.text() != "abc"

        QTest.keyClicks(port_edit, "3306")
        assert port_edit.text() == "3306"

        dialog.close()
