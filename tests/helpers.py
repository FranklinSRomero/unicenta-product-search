"""Helpers compartidos para pruebas.

Proporciona utilidades reutilizables: construccion de catalogos,
aserciones de inmutabilidad, y fabricas de mocks.
"""
from __future__ import annotations

from typing import Any, List, Optional
from unittest.mock import MagicMock

from consulta_productos.config.settings import DatabaseConfig
from consulta_productos.database.connection import DatabaseConnection
from consulta_productos.domain.catalog import CatalogBuilder, CatalogSnapshot
from consulta_productos.domain.product import Product


def build_catalog(*products: Product, version: int = 1) -> CatalogSnapshot:
    """Construir CatalogSnapshot desde productos usando CatalogBuilder.

    Args:
        *products: Productos a incluir en el catalogo.
        version: Version del catalogo (default: 1).

    Returns:
        CatalogSnapshot con los productos dados.
    """
    builder = CatalogBuilder(version=version)
    for product in products:
        builder.add_product(product)
    return builder.build()


def assert_immutable(value: Any) -> None:
    """Afirmar que un valor es inmutable (frozenset, tuple, str, etc.).

    Verifica que el valor NO sea de un tipo mutable conocido.

    Raises:
        AssertionError: Si el valor es de tipo mutable.
    """
    mutable_types = (list, set, dict, bytearray)
    assert not isinstance(value, mutable_types), (
        f"Expected immutable type, got {type(value).__name__}"
    )


def mock_db_factory(
    host: str = "localhost",
    port: int = 3306,
    execute_return: Optional[List[Any]] = None,
    execute_one_return: Any = None,
    test_connection_return: bool = True,
) -> MagicMock:
    """Crear un mock de DatabaseConnection configurable.

    Args:
        host: Host de base de datos (default: localhost).
        port: Puerto (default: 3306).
        execute_return: Valor de retorno para execute().
        execute_one_return: Valor de retorno para execute_one().
        test_connection_return: Valor de retorno para test_connection().

    Returns:
        MagicMock configurado como DatabaseConnection.
    """
    mock = MagicMock(spec=DatabaseConnection)
    mock.config = DatabaseConfig(
        host=host,
        port=port,
    )
    mock.execute.return_value = execute_return if execute_return is not None else []
    mock.execute_one.return_value = execute_one_return
    mock.test_connection.return_value = test_connection_return
    return mock
