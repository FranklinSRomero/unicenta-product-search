"""Ventana principal - implementación mínima para Fase 1."""
from __future__ import annotations

from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QCloseEvent
from PyQt5.QtWidgets import QLabel, QMainWindow, QStatusBar, QVBoxLayout, QWidget


class MainWindow(QMainWindow):
    """Ventana principal de la aplicación."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Consulta de Productos")
        self.resize(1200, 800)

        # Widget central
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        label = QLabel("Consulta de Productos\nFase 1 - Inicialización completada")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("font-size: 18px; color: #333;")
        layout.addWidget(label)

        self.setCentralWidget(central)

        # Barra de estado
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        status_bar.showMessage("Listo")

        # Restaurar geometría si está guardada
        self._restore_geometry()

    def _restore_geometry(self) -> None:
        """Restaurar geometría guardada."""
        # TODO: Implementar con QSettings
        pass

    def closeEvent(self, event: Optional[QCloseEvent]) -> None:  # noqa: N802
        """Guardar geometría al cerrar."""
        # TODO: Implementar con QSettings
        super().closeEvent(event)
