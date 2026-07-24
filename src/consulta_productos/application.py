"""Aplicación principal - PyQt5."""
from __future__ import annotations

import logging
import sys
from typing import List, Optional

from PyQt5.QtCore import QCoreApplication, Qt
from PyQt5.QtWidgets import QApplication

from consulta_productos.config import ensure_dirs, get_resource_path, settings
from consulta_productos.database import DatabaseConnection
from consulta_productos.logging.setup import setup_logging
from consulta_productos.ui.main_window import MainWindow


class ConsultaProductosApp:
    """Aplicación principal."""

    def __init__(self) -> None:
        self._app: Optional[QApplication] = None
        self._main_window: Optional[MainWindow] = None

    def run(self, argv: List[str]) -> int:
        """Ejecutar aplicación."""
        # Configurar high DPI antes de crear QApplication
        for attr_name, attr_value in (
            ("AA_EnableHighDpiScaling", 0x00008000),
            ("AA_UseHighDpiPixmaps", 0x00002000),
        ):
            try:
                attr = getattr(Qt, attr_name)
            except AttributeError:
                attr = attr_value
            QCoreApplication.setAttribute(attr, True)

        self._app = QApplication(argv)
        self._app.setApplicationName("ConsultaProductos")
        self._app.setApplicationVersion("0.1.1")
        self._app.setOrganizationName("Frank")
        self._app.setOrganizationDomain("consultaproductos.local")

        # Crear directorios y cargar configuración
        ensure_dirs()
        settings.load()

        # Configurar logging
        setup_logging()
        logger = logging.getLogger(__name__)
        logger.info("Iniciando ConsultaProductos v0.1.1")

        # Cargar estilos
        self._load_stylesheet()

        # Crear conexión a BD
        db_config = settings.database
        conn = DatabaseConnection(db_config)

        # Crear ventana principal
        self._main_window = MainWindow(db_connection=conn)
        self._main_window.show()

        logger.info("Ventana principal mostrada")
        return self._app.exec_()

    def _load_stylesheet(self) -> None:
        """Cargar QSS desde recursos."""
        if self._app is None:
            return
        try:
            qss_path = get_resource_path("styles.qss")
            if qss_path.exists():
                self._app.setStyleSheet(qss_path.read_text(encoding="utf-8"))
        except Exception as e:
            logging.warning("No se pudo cargar stylesheet: %s", e)


def main() -> int:
    """Punto de entrada."""
    app = ConsultaProductosApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
