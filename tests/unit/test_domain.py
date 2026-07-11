"""Pruebas unitarias para modelos de dominio."""
from __future__ import annotations

from decimal import Decimal
from typing import Tuple

import pytest
from consulta_productos.domain.catalog import CatalogSnapshot
from consulta_productos.domain.product import Product
from consulta_productos.domain.search_query import (
    FilterState,
    PriceRange,
    SearchRequest,
    SearchResult,
    SortMode,
    StockState,
)

from tests.fixtures.sample_products import (
    build_sample_catalog,
    build_sample_products,
)


class TestProduct:
    """Pruebas para el modelo Product."""

    @pytest.fixture
    def products(self) -> Tuple[Product, ...]:
        return tuple(build_sample_products())

    @pytest.mark.unit
    def test_product_created(self, products: Tuple[Product, ...]) -> None:
        p = products[0]
        assert p.id == "001"
        assert p.name == "CUADERNO 50 HOJAS NORMA IMAGENES"
        assert isinstance(p.price_sell, Decimal)
        assert p.stock_total == Decimal("150")

    @pytest.mark.unit
    def test_stock_state_positive(self, products: Tuple[Product, ...]) -> None:
        assert products[0].stock_state == "POSITIVO"

    @pytest.mark.unit
    def test_stock_state_zero(self, products: Tuple[Product, ...]) -> None:
        assert products[3].stock_state == "CERO"

    @pytest.mark.unit
    def test_stock_state_negative(self, products: Tuple[Product, ...]) -> None:
        assert products[2].stock_state == "NEGATIVO"
        assert products[2].stock_total == Decimal("-8")

    @pytest.mark.unit
    def test_product_type_service(self, products: Tuple[Product, ...]) -> None:
        assert products[4].product_type_label == "Servicio"

    @pytest.mark.unit
    def test_product_type_scale(self, products: Tuple[Product, ...]) -> None:
        assert products[5].product_type_label == "Peso"

    @pytest.mark.unit
    def test_product_type_composite(self, products: Tuple[Product, ...]) -> None:
        assert products[6].product_type_label == "Compuesto"

    @pytest.mark.unit
    def test_product_type_default(self, products: Tuple[Product, ...]) -> None:
        assert products[0].product_type_label == "Producto"

    @pytest.mark.unit
    def test_search_text_generated(self, products: Tuple[Product, ...]) -> None:
        p = products[0]
        assert "cuaderno" in p.search_text
        assert "norma" in p.search_text
        assert "hojas" in p.search_text
        assert "tapa" in p.search_text
        assert "cuadriculado" in p.search_text

    @pytest.mark.unit
    def test_name_tokens(self, products: Tuple[Product, ...]) -> None:
        p = products[0]
        assert p.name_tokens == ("CUADERNO", "50", "HOJAS", "NORMA", "IMAGENES")

    @pytest.mark.unit
    def test_search_tokens(self, products: Tuple[Product, ...]) -> None:
        p = products[0]
        assert "cuaderno" in p.search_tokens
        assert "7702111760837" in p.search_tokens
        assert "ref001" in p.search_tokens
        assert "norma" in p.search_tokens
        assert "cuadernos" in p.search_tokens

    @pytest.mark.unit
    def test_empty_reference_and_code(self, products: Tuple[Product, ...]) -> None:
        p = products[5]
        assert p.reference == ""
        assert p.code == ""
        assert p.codetype is None
        assert p.supplier_id is None
        assert p.uom_id is None

    @pytest.mark.unit
    def test_search_text_with_empty_fields(self, products: Tuple[Product, ...]) -> None:
        p = products[5]
        assert "borrador" in p.search_text
        assert "nato" in p.search_text or "nata" in p.search_text


class TestCatalogSnapshot:
    """Pruebas para CatalogSnapshot."""

    @pytest.fixture
    def catalog(self) -> CatalogSnapshot:
        return build_sample_catalog(version=1)

    @pytest.mark.unit
    def test_catalog_created(self, catalog: CatalogSnapshot) -> None:
        assert catalog.version == 1
        assert catalog.count == 7

    @pytest.mark.unit
    def test_get_product_by_index(self, catalog: CatalogSnapshot) -> None:
        p = catalog.get_product(0)
        assert p is not None
        assert p.id == "001"

    @pytest.mark.unit
    def test_get_product_by_id(self, catalog: CatalogSnapshot) -> None:
        p = catalog.get_product_by_id("003")
        assert p is not None
        assert p.name == "RESALTADOR MINI"

    @pytest.mark.unit
    def test_get_product_by_id_not_found(self, catalog: CatalogSnapshot) -> None:
        assert catalog.get_product_by_id("999") is None

    @pytest.mark.unit
    def test_catalog_builder_creates_indexes(self, catalog: CatalogSnapshot) -> None:
        assert "cuaderno" in catalog.token_index
        assert len(catalog.token_index["cuaderno"]) >= 2
        assert "CAT001" in catalog.category_index
        assert len(catalog.category_index["CAT001"]) == 2
        assert "POSITIVO" in catalog.stock_index
        assert "NEGATIVO" in catalog.stock_index
        assert "CERO" in catalog.stock_index
        assert len(catalog.stock_index["NEGATIVO"]) == 2

    @pytest.mark.unit
    def test_multiple_builds_different_versions(self) -> None:
        cat1 = build_sample_catalog(version=1)
        cat2 = build_sample_catalog(version=2)
        assert cat1.version == 1
        assert cat2.version == 2
        assert cat1 is not cat2


class TestFilterState:
    """Pruebas para FilterState."""

    @pytest.mark.unit
    def test_empty(self) -> None:
        fs = FilterState()
        assert fs.is_empty() is True

    @pytest.mark.unit
    def test_with_categories(self) -> None:
        fs = FilterState(categories=frozenset(["CAT001"]))
        assert fs.is_empty() is False

    @pytest.mark.unit
    def test_with_suppliers(self) -> None:
        fs = FilterState(suppliers=frozenset(["SUP001"]))
        assert fs.is_empty() is False

    @pytest.mark.unit
    def test_with_stock_states(self) -> None:
        fs = FilterState(stock_states=frozenset([StockState.POSITIVE]))
        assert fs.is_empty() is False

    @pytest.mark.unit
    def test_with_price_range(self) -> None:
        fs = FilterState(price_range=PriceRange(Decimal("0"), Decimal("10000")))
        assert fs.is_empty() is False


class TestSearchRequest:
    """Pruebas para SearchRequest."""

    @pytest.mark.unit
    def test_create_default_sort(self) -> None:
        req = SearchRequest(
            session_id="s1",
            request_version=1,
            catalog_version=1,
            query="cuaderno",
            filters=FilterState(),
        )
        assert req.sort_mode == SortMode.RELEVANCE
        assert req.session_id == "s1"

    @pytest.mark.unit
    def test_create_with_sort(self) -> None:
        req = SearchRequest(
            session_id="s1",
            request_version=1,
            catalog_version=1,
            query="cuaderno",
            filters=FilterState(),
            sort_mode=SortMode.NAME,
        )
        assert req.sort_mode == SortMode.NAME


class TestSearchResult:
    """Pruebas para SearchResult."""

    @pytest.mark.unit
    def test_create(self) -> None:
        result = SearchResult(
            session_id="s1",
            request_version=1,
            catalog_version=1,
            product_indices=(0, 1, 2),
            total_count=3,
            facets=(),
            suggestions=(),
            elapsed_ms=15.5,
        )
        assert result.total_count == 3
        assert result.elapsed_ms == 15.5
