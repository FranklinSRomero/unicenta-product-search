"""Rutas de recursos."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def get_resource_path(relative: str) -> Path:
    """Obtener ruta absoluta a recurso, funciona en dev y PyInstaller."""
    if hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
    else:
        # paths.py está en src/consulta_productos/config/
        base = Path(__file__).parent.parent.parent.parent
    return base / "resources" / relative


def get_synonyms_path() -> Path:
    return get_resource_path("synonyms.json")


def get_spelling_aliases_path() -> Path:
    return get_resource_path("spelling_aliases.json")


def get_abbreviations_path() -> Path:
    return get_resource_path("abbreviations.json")


def get_stopwords_path() -> Path:
    return get_resource_path("stopwords.json")


def get_protected_patterns_path() -> Path:
    return get_resource_path("protected_patterns.json")


def get_use_cases_path() -> Path:
    return get_resource_path("use_cases.json")


def get_ranking_policy_path() -> Path:
    return get_resource_path("ranking_policy.json")


def get_styles_path() -> Path:
    return get_resource_path("styles.qss")


def get_icons_dir() -> Path:
    return get_resource_path("icons")


def get_app_data_dir() -> Path:
    """Directorio de datos de la aplicación (%APPDATA%/ConsultaProductos)."""
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    return Path(base) / "ConsultaProductos"


def get_log_dir() -> Path:
    """Directorio de logs (%LOCALAPPDATA%/ConsultaProductos/logs)."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / "ConsultaProductos" / "logs"


def ensure_dirs() -> None:
    """Crear directorios necesarios si no existen."""
    get_app_data_dir().mkdir(parents=True, exist_ok=True)
    get_log_dir().mkdir(parents=True, exist_ok=True)
