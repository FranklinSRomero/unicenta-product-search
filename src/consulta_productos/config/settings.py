"""Configuración de la aplicación."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from dotenv import load_dotenv


@dataclass
class DatabaseConfig:
    """Configuración de base de datos."""

    host: str = "localhost"
    port: int = 3306
    database: str = ""
    user: str = ""
    password: str = ""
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
        """Cargar configuración desde archivo y variables de entorno."""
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
        database.password = os.environ.get("DB_PASSWORD", database.password)
        database.location_id = os.environ.get("LOCATION_ID", database.location_id)
        env_port = os.environ.get("DB_PORT")
        if env_port and env_port.isdigit():
            database.port = int(env_port)

    def save(self) -> None:
        """Guardar configuración (sin contraseña)."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        data = {
            "host": self.database.host,
            "port": self.database.port,
            "database": self.database.database,
            "user": self.database.user,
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

    def _apply_dict(self, data: Dict[str, Any]) -> None:
        self.database.host = data.get("host", self.database.host)
        self.database.port = data.get("port", self.database.port)
        self.database.database = data.get("database", self.database.database)
        self.database.user = data.get("user", self.database.user)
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
