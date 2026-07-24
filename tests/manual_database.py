"""Configuración compartida para verificaciones manuales contra MariaDB."""
from __future__ import annotations

from consulta_productos.config import AppConfig, DatabaseConfig


def load_database_config() -> DatabaseConfig:
    """Cargar credenciales desde .env o la configuración de la aplicación."""
    config = AppConfig()
    config.load()
    if not config.database.database or not config.database.user:
        raise SystemExit("Configure DB_NAME y DB_USER en .env o en la aplicación antes de ejecutar esta verificación.")
    return config.database
