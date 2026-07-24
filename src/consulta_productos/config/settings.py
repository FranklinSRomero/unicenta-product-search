"""Configuración de la aplicación."""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from dotenv import load_dotenv

from consulta_productos.config.credential_store import (
    CredentialStore,
    CredentialStoreError,
    create_credential_store,
)

logger = logging.getLogger(__name__)


@dataclass
class DatabaseConfig:
    """Configuración de base de datos."""

    host: str = "localhost"
    port: int = 3306
    database: str = ""
    user: str = ""
    password: str = ""
    remember_password: bool = True
    location_id: str = "0"
    connect_timeout: int = 5
    read_timeout: int = 30
    write_timeout: int = 30


@dataclass
class AppConfig:
    """Configuración general de la aplicación."""

    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    window_geometry: Optional[Tuple[int, int, int, int]] = None
    visible_columns: Tuple[str, ...] = field(
        default_factory=lambda: (
            "reference",
            "code",
            "name",
            "category_name",
            "supplier_name",
            "price_sell",
            "stock_total",
            "uom_name",
            "product_type",
        )
    )
    restore_sessions: bool = True
    max_search_results: int = 500
    debounce_ms: int = 200
    search_workers: int = 2

    @property
    def config_dir(self) -> Path:
        """Directorio de configuración (%APPDATA%/ConsultaProductos)."""
        base = os.environ.get("APPDATA") or Path.home() / ".config"
        return Path(base) / "ConsultaProductos"

    @property
    def config_file(self) -> Path:
        """Archivo de configuración."""
        return self.config_dir / "config.json"

    @property
    def log_dir(self) -> Path:
        """Directorio de logs (%LOCALAPPDATA%/ConsultaProductos/logs)."""
        base = os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share"
        return Path(base) / "ConsultaProductos" / "logs"

    def load(self) -> None:
        """Cargar configuración, secretos seguros y anulaciones de entorno."""
        load_dotenv()
        if self.config_file.exists():
            try:
                with open(self.config_file, encoding="utf-8") as f:
                    data = json.load(f)
                self._apply_dict(data)
            except Exception:
                pass  # Silenciar errores, usar defaults

        database = self.database
        database.host = os.environ.get("DB_HOST", database.host)
        database.database = os.environ.get("DB_NAME", database.database)
        database.user = os.environ.get("DB_USER", database.user)
        database.location_id = os.environ.get("LOCATION_ID", database.location_id)
        env_port = os.environ.get("DB_PORT")
        if env_port and env_port.isdigit():
            database.port = int(env_port)

        # DB_PASSWORD conserva prioridad para despliegues administrados.
        # Si no existe, recuperar el secreto del almacén seguro del sistema.
        env_password = os.environ.get("DB_PASSWORD")
        if env_password is not None:
            database.password = env_password
        elif database.remember_password:
            try:
                store = self._create_credential_store()
                if store.available:
                    saved_password = store.load_password()
                    if saved_password is not None:
                        self.database.password = saved_password
            except (CredentialStoreError, OSError) as exc:
                logger.warning("No se pudo recuperar la contraseña guardada: %s", exc)

    def save(self) -> None:
        """Guardar configuración (sin contraseña)."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        data = {
            "host": self.database.host,
            "port": self.database.port,
            "database": self.database.database,
            "user": self.database.user,
            "remember_password": self.database.remember_password,
            "location_id": self.database.location_id,
            "connect_timeout": self.database.connect_timeout,
            "window_geometry": self.window_geometry,
            "visible_columns": list(self.visible_columns),
            "restore_sessions": self.restore_sessions,
            "max_search_results": self.max_search_results,
            "debounce_ms": self.debounce_ms,
            "search_workers": self.search_workers,
        }
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def _create_credential_store(self) -> CredentialStore:
        """Crear el almacén seguro correspondiente a la plataforma actual."""
        return create_credential_store(self.config_dir)

    def remember_database_password(self) -> bool:
        """Guardar o eliminar la contraseña según la preferencia del usuario.

        La contraseña nunca se escribe en ``config.json``. Devuelve ``True`` si
        la operación solicitada quedó atendida y ``False`` si no existe un
        backend seguro o este rechazó la operación.
        """
        store = self._create_credential_store()

        if not self.database.remember_password:
            if not store.available:
                return True
            try:
                store.delete_password()
                return True
            except (CredentialStoreError, OSError) as exc:
                logger.warning("No se pudo eliminar la contraseña guardada: %s", exc)
                return False

        if not store.available:
            logger.warning("No hay un almacén seguro disponible para recordar la contraseña")
            return False

        try:
            if self.database.password:
                store.save_password(self.database.password)
            else:
                store.delete_password()
            return True
        except (CredentialStoreError, OSError) as exc:
            logger.warning("No se pudo guardar la contraseña de forma segura: %s", exc)
            return False

    def _apply_dict(self, data: Dict[str, Any]) -> None:
        self.database.host = data.get("host", self.database.host)
        self.database.port = data.get("port", self.database.port)
        self.database.database = data.get("database", self.database.database)
        self.database.user = data.get("user", self.database.user)
        self.database.remember_password = data.get(
            "remember_password", self.database.remember_password
        )
        self.database.location_id = data.get("location_id", self.database.location_id)
        self.database.connect_timeout = data.get("connect_timeout", self.database.connect_timeout)
        self.window_geometry = tuple(data["window_geometry"]) if data.get("window_geometry") else None
        self.visible_columns = tuple(data.get("visible_columns", self.visible_columns))
        self.restore_sessions = data.get("restore_sessions", self.restore_sessions)
        self.max_search_results = data.get("max_search_results", self.max_search_results)
        self.debounce_ms = data.get("debounce_ms", self.debounce_ms)
        self.search_workers = data.get("search_workers", self.search_workers)


# Instancia global
settings = AppConfig()
