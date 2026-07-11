"""Excepciones de base de datos."""
from __future__ import annotations


class DatabaseError(Exception):
    """Excepción base de base de datos."""


class ConnectionError(DatabaseError):
    """Error de conexión a MariaDB."""


class QueryError(DatabaseError):
    """Error en ejecución de consulta."""


class ConfigurationError(DatabaseError):
    """Error de configuración de base de datos."""


class TableNotFoundError(QueryError):
    """Tabla no encontrada."""


class ColumnNotFoundError(QueryError):
    """Columna no encontrada."""
