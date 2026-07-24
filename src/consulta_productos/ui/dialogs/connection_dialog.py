"""Diálogo de conexión a base de datos."""
from __future__ import annotations

import logging
from typing import Optional

from PyQt5.QtCore import QObject, Qt, QThread, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QIntValidator
from PyQt5.QtWidgets import (
    QCheckBox,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QWidget,
)

from consulta_productos.config.settings import DatabaseConfig
from consulta_productos.database.connection import DatabaseConnection
from consulta_productos.ui.dialogs.base_dialog import _BaseDialog

logger = logging.getLogger(__name__)


class ConnectionWorker(QObject):
    """Worker para probar conexión en QThread separado."""

    finished = pyqtSignal(bool, str)
    """Emitido cuando la prueba de conexión termina. (success, error_msg)"""

    def __init__(self, config: DatabaseConfig) -> None:
        super().__init__()
        self._config = config

    @pyqtSlot()
    def run(self) -> None:
        """Ejecutar test de conexión en el hilo de trabajo."""
        try:
            conn = DatabaseConnection(self._config)
            result = conn.test_connection()
            self.finished.emit(result, "" if result else "Conexión fallida")
        except Exception as e:
            self.finished.emit(False, str(e))


class ConnectionDialog(_BaseDialog):
    """Diálogo modal para configurar y probar conexión a base de datos.

    Emite connection_accepted(DatabaseConfig) cuando la conexión es exitosa.
    """

    connection_accepted = pyqtSignal(DatabaseConfig)

    def __init__(
        self,
        config: DatabaseConfig,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._config = DatabaseConfig(
            host=config.host,
            port=config.port,
            database=config.database,
            user=config.user,
            password=config.password,
            remember_password=config.remember_password,
            location_id=config.location_id,
        )
        self._modified_config = DatabaseConfig(
            host=config.host,
            port=config.port,
            database=config.database,
            user=config.user,
            password=config.password,
            remember_password=config.remember_password,
            location_id=config.location_id,
        )
        self._thread: Optional[QThread] = None
        self._worker: Optional[ConnectionWorker] = None
        self._testing = False

        self.setWindowTitle("Conexión a Base de Datos")
        self.setMinimumWidth(420)

        self._setup_ui()

    def _setup_ui(self) -> None:
        """Construir la interfaz del diálogo."""
        # Campos del formulario
        form = QFormLayout()
        form.setLabelAlignment(
            Qt.AlignRight | Qt.AlignVCenter,  # type: ignore[attr-defined]
        )

        self.host_edit = QLineEdit(self._config.host)
        self.host_edit.setPlaceholderText("localhost")
        form.addRow("Host:", self.host_edit)

        self.port_edit = QLineEdit(str(self._config.port))
        self.port_edit.setValidator(QIntValidator(1, 65535, self))
        self.port_edit.setPlaceholderText("3306")
        form.addRow("Puerto:", self.port_edit)

        self.database_edit = QLineEdit(self._config.database)
        self.database_edit.setPlaceholderText("nombre_bd")
        form.addRow("Base de datos:", self.database_edit)

        self.user_edit = QLineEdit(self._config.user)
        self.user_edit.setPlaceholderText("usuario")
        form.addRow("Usuario:", self.user_edit)

        self.password_edit = QLineEdit(self._config.password)
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.setPlaceholderText("contraseña")
        form.addRow("Contraseña:", self.password_edit)

        self.remember_password_check = QCheckBox(
            "Recordar contraseña de forma segura en este equipo"
        )
        self.remember_password_check.setChecked(self._config.remember_password)
        self.remember_password_check.setToolTip(
            "La contraseña no se guarda en config.json; se utiliza el almacén "
            "seguro del sistema operativo."
        )
        form.addRow("", self.remember_password_check)

        self.location_edit = QLineEdit(self._config.location_id)
        self.location_edit.setPlaceholderText("0")
        form.addRow("ID Sucursal:", self.location_edit)

        # Conectar cambios de campos a la actualización del config
        self.host_edit.textChanged.connect(self._on_field_changed)
        self.port_edit.textChanged.connect(self._on_field_changed)
        self.database_edit.textChanged.connect(self._on_field_changed)
        self.user_edit.textChanged.connect(self._on_field_changed)
        self.password_edit.textChanged.connect(self._on_field_changed)
        self.remember_password_check.toggled.connect(self._on_field_changed)
        self.location_edit.textChanged.connect(self._on_field_changed)

        # Indicador de prueba
        self._status_label = QLabel("")
        form.addRow(self._status_label)

        # Grupo de conexión
        group = QGroupBox("Configuración de conexión")
        group.setLayout(form)

        # Botones
        self._button_box = QDialogButtonBox()
        self._connect_btn = self._button_box.addButton(
            "Conectar",
            QDialogButtonBox.AcceptRole,
        )
        self._cancel_btn = self._button_box.addButton(
            "Cancelar",
            QDialogButtonBox.RejectRole,
        )
        assert self._connect_btn is not None
        assert self._cancel_btn is not None

        self._connect_btn.clicked.connect(self._on_connect)
        self._cancel_btn.clicked.connect(self.reject)

        self._setup_layout(group, self._button_box)

    def _on_field_changed(self) -> None:
        """Actualizar config modificada cuando cambia un campo."""
        self._modified_config.host = self.host_edit.text()
        try:
            self._modified_config.port = int(self.port_edit.text())
        except (ValueError, TypeError):
            self._modified_config.port = 3306
        self._modified_config.database = self.database_edit.text()
        self._modified_config.user = self.user_edit.text()
        self._modified_config.password = self.password_edit.text()
        self._modified_config.remember_password = self.remember_password_check.isChecked()
        self._modified_config.location_id = self.location_edit.text()

    def _on_connect(self) -> None:
        """Manejar clic en Conectar."""
        if self._testing:
            return

        self._testing = True
        self._connect_btn.setEnabled(False)  # type: ignore[union-attr]
        self._cancel_btn.setEnabled(False)  # type: ignore[union-attr]
        self._status_label.setText("Conectando...")

        self._thread = QThread(self)
        self._worker = ConnectionWorker(self._modified_config)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_connection_result)
        self._worker.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._thread.deleteLater)
        self._worker.finished.connect(self._worker.deleteLater)

        self._thread.start()

    def _on_connection_result(self, success: bool, error_msg: str) -> None:
        """Manejar resultado de la prueba de conexión."""
        self._testing = False
        self._connect_btn.setEnabled(True)  # type: ignore[union-attr]
        self._cancel_btn.setEnabled(True)  # type: ignore[union-attr]

        if success:
            self._status_label.setText("Conectado exitosamente")
            self._config = DatabaseConfig(
                host=self._modified_config.host,
                port=self._modified_config.port,
                database=self._modified_config.database,
                user=self._modified_config.user,
                password=self._modified_config.password,
                remember_password=self._modified_config.remember_password,
                location_id=self._modified_config.location_id,
            )
            self.connection_accepted.emit(self._config)
            self.accept()
        else:
            self._status_label.setText("Error de conexión")
            QMessageBox.critical(
                self,
                "Error de Conexión",
                f"No se pudo conectar a la base de datos:\n{error_msg}",
            )

    def get_config(self) -> DatabaseConfig:
        """Obtener la configuración actual (aceptada)."""
        return self._config
