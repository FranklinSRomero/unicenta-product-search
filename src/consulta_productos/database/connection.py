"""Conexión y pool de conexiones a MariaDB."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Dict, Generator, List, Optional, Tuple

import pymysql
from pymysql.connections import Connection
from pymysql.cursors import DictCursor

from consulta_productos.config.settings import DatabaseConfig


@dataclass
class DatabaseError(Exception):
    """Error base de base de datos."""

    message: str
    code: Optional[int] = None

    def __str__(self) -> str:
        return f"[DB Error {self.code or '?'}] {self.message}"


class ConnectionError(DatabaseError):
    """Error de conexión."""

    pass


class QueryError(DatabaseError):
    """Error en consulta."""

    pass


class ConfigError(DatabaseError):
    """Error de configuración."""

    pass


class DatabaseConnection:
    """Gestor de conexión única a MariaDB (sin pool para simplicidad)."""

    def __init__(self, config: DatabaseConfig) -> None:
        self.config = config
        self._conn: Optional["Connection[Any]"] = None

    def connect(self) -> "Connection[Any]":
        """Establecer conexión."""
        if self._conn is not None:
            try:
                self._conn.ping(reconnect=True)
                return self._conn
            except Exception:
                self._conn = None

        try:
            self._conn = pymysql.connect(
                host=self.config.host,
                port=self.config.port,
                user=self.config.user,
                password=self.config.password,
                database=self.config.database,
                charset="utf8mb4",
                cursorclass=DictCursor,
                autocommit=True,
                connect_timeout=self.config.connect_timeout,
                read_timeout=self.config.read_timeout,
                write_timeout=self.config.write_timeout,
            )
            return self._conn
        except pymysql.err.OperationalError as e:
            code, msg = e.args
            raise ConnectionError(f"No se pudo conectar a MariaDB: {msg}", code)
        except Exception as e:
            raise ConnectionError(f"Error inesperado conectando: {e}")

    def close(self) -> None:
        """Cerrar conexión."""
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None

    @contextmanager
    def cursor(self) -> Generator[DictCursor, None, None]:
        """Context manager para cursor."""
        conn = self.connect()
        cursor = conn.cursor()
        try:
            yield cursor
        except pymysql.err.ProgrammingError as e:
            code, msg = e.args
            raise QueryError(f"Error en consulta SQL: {msg}", code)
        except pymysql.err.OperationalError as e:
            code, msg = e.args
            raise ConnectionError(f"Error operacional: {msg}", code)
        except Exception as e:
            raise QueryError(f"Error ejecutando consulta: {e}")
        finally:
            cursor.close()

    def execute(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> List[Dict[str, Any]]:
        """Ejecutar SELECT y retornar todas las filas."""
        with self.cursor() as cur:
            cur.execute(query, params or ())
            result = cur.fetchall()
            return list(result)

    def execute_one(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> Optional[Dict[str, Any]]:
        """Ejecutar SELECT y retornar una fila."""
        with self.cursor() as cur:
            cur.execute(query, params or ())
            return cur.fetchone()

    def test_connection(self) -> bool:
        """Probar conexión."""
        try:
            with self.cursor() as cur:
                cur.execute("SELECT 1")
                return cur.fetchone() is not None
        except Exception:
            return False
