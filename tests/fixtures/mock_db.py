"""Mock de DatabaseConnection para pruebas sin base de datos real.

Proporciona un context manager que parchea DatabaseConnection
para usar en entornos CI sin MariaDB disponible.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Generator, Optional
from unittest.mock import MagicMock, patch

import pytest

from consulta_productos.config.settings import DatabaseConfig
from consulta_productos.database.connection import DatabaseConnection


def create_mock_db_connection(config: Optional[DatabaseConfig] = None) -> MagicMock:
    """Crear un mock de DatabaseConnection con comportamiento por defecto.

    Args:
        config: DatabaseConfig opcional. Si no se provee, usa defaults.

    Returns:
        MagicMock configurado como DatabaseConnection.
    """
    mock = MagicMock(spec=DatabaseConnection)
    mock.config = config or DatabaseConfig()
    mock.test_connection.return_value = True
    mock.execute.return_value = []
    mock.execute_one.return_value = None
    return mock


@contextmanager
def patch_database_connection(
    mock_instance: Optional[MagicMock] = None,
) -> Generator[MagicMock, None, None]:
    """Context manager que parchea DatabaseConnection con un mock.

    Uso tipico:
        with patch_database_connection() as mock_conn:
            # DatabaseConnection(...) devuelve mock_conn
            conn = DatabaseConnection(DatabaseConfig())
            assert conn.test_connection() is True

    Args:
        mock_instance: Mock especifico o None para crear uno default.

    Yields:
        La instancia mock de DatabaseConnection.
    """
    mock = mock_instance or create_mock_db_connection()
    with patch(
        "consulta_productos.database.connection.DatabaseConnection",
        return_value=mock,
    ):
        yield mock


@pytest.fixture(scope="function")
def mock_db() -> Generator[MagicMock, None, None]:
    """Fixture pytest que provee un DatabaseConnection mockeado.

    La conexion mockeada devuelve resultados vacios por defecto.
    Las pruebas pueden reconfigurar el mock segun necesiten.
    """
    from consulta_productos.database.connection import DatabaseConnection

    mock = MagicMock(spec=DatabaseConnection)
    mock.config = DatabaseConfig()
    mock.test_connection.return_value = True
    mock.execute.return_value = []
    mock.execute_one.return_value = None

    with patch(
        "consulta_productos.database.connection.DatabaseConnection",
        return_value=mock,
    ):
        yield mock
