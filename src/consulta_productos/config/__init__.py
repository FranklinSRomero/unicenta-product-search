"""Config package."""
from consulta_productos.config.paths import (
    ensure_dirs,
    get_app_data_dir,
    get_icons_dir,
    get_log_dir,
    get_resource_path,
    get_styles_path,
    get_synonyms_path,
)
from consulta_productos.config.settings import AppConfig, DatabaseConfig, settings

__all__ = [
    "settings",
    "DatabaseConfig",
    "AppConfig",
    "get_resource_path",
    "get_synonyms_path",
    "get_styles_path",
    "get_icons_dir",
    "get_app_data_dir",
    "get_log_dir",
    "ensure_dirs",
]
