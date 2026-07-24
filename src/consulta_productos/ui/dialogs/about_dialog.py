"""Diálogo Acerca de."""
from __future__ import annotations

import sys
from typing import Optional

from PyQt5.QtCore import QT_VERSION_STR, Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QApplication,
    QDialogButtonBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from consulta_productos.ui.dialogs.base_dialog import _BaseDialog


class AboutDialog(_BaseDialog):
    """Diálogo modal Acerca de con información de la aplicación."""

    def _close_dialog(self) -> None:
        """Cerrar el diálogo."""
        self.close()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        app = QApplication.instance()
        app_name = app.applicationName() if app is not None else "ConsultaProductos"
        app_version = app.applicationVersion() if app is not None else "0.1.0"

        self.setWindowTitle(f"Acerca de {app_name}")
        self.setMinimumWidth(360)
        self.setModal(True)

        # Título
        title = QLabel(app_name)
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]

        # Versión
        version_label = QLabel(f"Versión {app_version}")
        version_label.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]
        self.version_label = version_label

        # Información del sistema
        info = QLabel(
            f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}\n"
            f"PyQt5 {QT_VERSION_STR}\n"
            f"Plataforma: {sys.platform}",
        )
        info.setAlignment(Qt.AlignCenter)  # type: ignore[attr-defined]
        info.setWordWrap(True)

        # Botón Cerrar
        button_box = QDialogButtonBox(QDialogButtonBox.Close)
        button_box.rejected.connect(self._close_dialog)

        # Layout
        layout = QVBoxLayout(self)
        layout.addSpacing(16)
        layout.addWidget(title)
        layout.addSpacing(4)
        layout.addWidget(version_label)
        layout.addSpacing(16)
        layout.addWidget(info)
        layout.addSpacing(16)
        layout.addWidget(button_box)
        self.setLayout(layout)
