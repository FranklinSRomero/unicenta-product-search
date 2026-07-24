"""Pruebas unitarias para fixtures compartidos (conftest + mock_db)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from consulta_productos.config.settings import AppConfig, DatabaseConfig
from consulta_productos.domain.catalog import CatalogSnapshot
from consulta_productos.domain.search_query import SearchRequest, SearchResult

from tests.fixtures.mock_db import (
    create_mock_db_connection,
    patch_database_connection,
)


class TestTempConfig:
    """Pruebas para fixture temp_config."""

    @pytest.mark.unit
    def test_temp_config_defaults(self, temp_config: AppConfig) -> None:
        """temp_config debe tener valores por defecto sin cargar de disco."""
        assert temp_config.database.host == "localhost"
        assert temp_config.database.port == 3306
        assert temp_config.max_search_results == 500
        assert temp_config.debounce_ms == 200
        assert temp_config.search_workers == 2

    @pytest.mark.unit
    def test_temp_config_is_mutable(self, temp_config: AppConfig) -> None:
        """temp_config debe ser mutable para pruebas."""
        temp_config.database.host = "testhost"
        assert temp_config.database.host == "testhost"
        temp_config.max_search_results = 100
        assert temp_config.max_search_results == 100

    @pytest.mark.unit
    def test_load_applies_database_environment_overrides(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """Las variables de entorno permiten configurar una instalación sin guardar secretos."""
        monkeypatch.setattr(AppConfig, "config_file", tmp_path / "missing-config.json")
        monkeypatch.setenv("DB_HOST", "database.example.test")
        monkeypatch.setenv("DB_PORT", "3307")
        monkeypatch.setenv("DB_NAME", "catalog")
        monkeypatch.setenv("DB_USER", "reader")
        monkeypatch.setenv("DB_PASSWORD", "from-environment")
        monkeypatch.setenv("LOCATION_ID", "4")

        config = AppConfig()
        config.load()

        assert config.database == DatabaseConfig(
            host="database.example.test",
            port=3307,
            database="catalog",
            user="reader",
            password="from-environment",
            location_id="4",
        )


class TestMockDb:
    """Pruebas para mock_db fixture y helpers."""

    @pytest.mark.unit
    def test_create_mock_db_defaults(self) -> None:
        """create_mock_db_connection debe crear mock con defaults."""
        mock = create_mock_db_connection()
        assert mock.test_connection() is True
        assert mock.execute() == []

    @pytest.mark.unit
    def test_create_mock_db_with_config(self) -> None:
        """create_mock_db_connection debe aceptar config personalizada."""
        config = DatabaseConfig(host="customhost", port=3307)
        mock = create_mock_db_connection(config=config)
        assert mock.config.host == "customhost"
        assert mock.config.port == 3307
        assert mock.test_connection() is True

    @pytest.mark.unit
    def test_patch_database_connection_context(self) -> None:
        """patch_database_connection debe parchear DatabaseConnection."""
        with patch_database_connection() as mock_conn:
            assert mock_conn.test_connection() is True

    @pytest.mark.unit
    def test_mock_db_fixture(self, mock_db: Any) -> None:
        """mock_db fixture debe proveer un DatabaseConnection mockeado."""
        assert mock_db.test_connection() is True
        assert mock_db.execute() == []


class TestSharedFixtures:
    """Pruebas para fixtures definidos en tests/conftest.py."""

    @pytest.mark.unit
    def test_empty_catalog_fixture(self, empty_catalog: CatalogSnapshot) -> None:
        """empty_catalog debe ser un CatalogSnapshot válido sin productos."""
        assert empty_catalog.count == 0
        assert empty_catalog.version == 1
        assert isinstance(empty_catalog, CatalogSnapshot)

    @pytest.mark.unit
    def test_sample_request_fixture(self, sample_request: SearchRequest) -> None:
        """sample_request debe ser un SearchRequest válido."""
        assert sample_request.session_id == "s001"
        assert sample_request.query == "boligrafo"

    @pytest.mark.unit
    def test_sample_result_fixture(self, sample_result: SearchResult) -> None:
        """sample_result debe ser un SearchResult válido."""
        assert sample_result.total_count == 0
        assert sample_result.session_id == "s001"

    @pytest.mark.unit
    def test_engine_stub_fixture(self, engine_stub: Any) -> None:
        """engine_stub debe ser un mock de SearchEngine."""
        # Debe tener _catalog con version
        assert engine_stub._catalog.version == 1

        # search() debe devolver SearchResult
        from consulta_productos.domain.search_query import SearchResult as SearchResultType

        result = engine_stub.search()
        assert isinstance(result, SearchResultType)
        assert result.total_count == 1
