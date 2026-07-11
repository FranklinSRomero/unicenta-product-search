"""Fixtures compartidos para todas las pruebas.

Define fixtures reutilizables: catalogos vacíos, requests/results de muestra,
stubs de SearchEngine, y configuraciones temporales.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from unittest.mock import MagicMock

import pytest
from consulta_productos.config.settings import AppConfig, DatabaseConfig
from consulta_productos.database.connection import DatabaseConnection
from consulta_productos.domain.catalog import CatalogBuilder, CatalogSnapshot
from consulta_productos.domain.search_query import (
    FilterState,
    SearchRequest,
    SearchResult,
    SortMode,
)


@pytest.fixture
def empty_catalog() -> CatalogSnapshot:
    """CatalogSnapshot vacío usando CatalogBuilder."""
    return CatalogBuilder(version=1).build()


@pytest.fixture
def sample_request() -> SearchRequest:
    """SearchRequest de muestra para pruebas."""
    return SearchRequest(
        session_id="s001",
        request_version=1,
        catalog_version=1,
        query="boligrafo",
        filters=FilterState(),
        sort_mode=SortMode.RELEVANCE,
    )


@pytest.fixture
def sample_result() -> SearchResult:
    """SearchResult de muestra para pruebas."""
    return SearchResult(
        session_id="s001",
        request_version=1,
        catalog_version=1,
        product_indices=(),
        total_count=0,
        facets=(),
        suggestions=(),
        elapsed_ms=0.0,
    )


@pytest.fixture
def temp_config() -> AppConfig:
    """AppConfig temporal con valores por defecto (sin cargar de disco)."""
    return AppConfig()


@pytest.fixture
def sample_catalog() -> CatalogSnapshot:
    """CatalogSnapshot con productos de muestra."""
    from tests.fixtures.sample_products import build_sample_catalog

    return build_sample_catalog(version=1)


@pytest.fixture
def mock_db() -> MagicMock:
    """DatabaseConnection mockeado para pruebas sin base real.

    El mock devuelve resultados vacios por defecto.
    Las pruebas pueden reconfigurarlo.
    """
    mock = MagicMock(spec=DatabaseConnection)
    mock.config = DatabaseConfig()
    mock.test_connection.return_value = True
    mock.execute.return_value = []
    mock.execute_one.return_value = None
    return mock


@pytest.fixture
def engine_stub(mocker: Any) -> Any:
    """Stub de SearchEngine que devuelve resultados predecibles."""
    from consulta_productos.domain.search_query import SearchResult as SR
    from consulta_productos.search.engine import SearchEngine

    engine = mocker.MagicMock(spec=SearchEngine)
    engine.search.return_value = SR(
        session_id="s0001",
        request_version=1,
        catalog_version=1,
        product_indices=(0,),
        total_count=1,
        facets=(),
        suggestions=(),
        elapsed_ms=5.0,
    )
    engine._catalog = mocker.MagicMock()
    engine._catalog.version = 1
    return engine
