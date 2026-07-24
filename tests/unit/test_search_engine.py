"""Pruebas unitarias para el motor de búsqueda."""
from __future__ import annotations

import time
from decimal import Decimal
from typing import List, Tuple

import pytest
from consulta_productos.domain.catalog import CatalogBuilder, CatalogSnapshot
from consulta_productos.domain.product import Product
from consulta_productos.domain.search_query import (
    FilterState,
    PriceRange,
    SearchRequest,
    SortMode,
    StockState,
)
from consulta_productos.search.engine import SearchEngine
from consulta_productos.search.synonyms import SynonymEngine


def _make_product(
    name: str,
    category_id: str = "cat1",
    category_name: str = "Papeleria",
    code: str = "",
    reference: str = "",
    supplier_id: str = "",
    supplier_name: str = "",
    price: str = "10.00",
    stock: str = "50",
    uom_id: str = "u1",
    uom_name: str = "Unidad",
    is_service: bool = False,
    is_scale: bool = False,
    is_composite: bool = False,
    texttip: str = "",
    idx: int = 0,
) -> Tuple[Product, str]:
    """Crear producto para tests."""
    effective_code = code or f"code{idx:04d}"
    effective_ref = reference or f"ref{idx:04d}"
    search_text = f"{name} {effective_code} {effective_ref} {category_name} {supplier_name} {texttip}".lower().strip()
    search_tokens = tuple(search_text.split())
    name_tokens = tuple(name.lower().split())
    return (
        Product(
            id=f"p{idx:04d}",
            reference=effective_ref,
            code=effective_code,
            codetype=None,
            name=name,
            price_sell=Decimal(price),
            category_id=category_id,
            category_name=category_name,
            supplier_id=supplier_id or None,
            supplier_name=supplier_name,
            uom_id=uom_id or None,
            uom_name=uom_name,
            stock_total=Decimal(stock),
            is_service=is_service,
            is_scale=is_scale,
            is_composite=is_composite,
            texttip=texttip,
            memo_date=None,
            search_text=search_text,
            name_tokens=name_tokens,
            search_tokens=search_tokens,
        ),
        search_text,
    )


def _build_catalog(products: List[Product]) -> CatalogSnapshot:
    builder = CatalogBuilder(1)
    for p in products:
        builder.add_product(p)
    return builder.build()


@pytest.fixture
def sample_catalog() -> CatalogSnapshot:
    products: List[Product] = [
        _make_product("CUADERNO 50 HOJAS NORMA", idx=0)[0],
        _make_product("CUADERNO ARGOLLADO 100 HOJAS", idx=1)[0],
        _make_product("BOLIGRAFO AZUL", idx=2)[0],
        _make_product("BOLIGRAFO NEGRO PUNTA FINA", idx=3)[0],
        _make_product("MARCADOR PERMANENTE NEGRO", idx=4)[0],
        _make_product("MARCADOR RESALTADOR AMARILLO", idx=5)[0],
        _make_product("LAPIZ HB No. 2", idx=6)[0],
        _make_product("CINTA ADHESIVA 18mm x 50m", idx=7)[0],
        _make_product("CINTA EMPAQUE TRANSPARENTE", idx=8)[0],
        _make_product("POST-IT 3x3 AMARILLO", idx=9)[0],
    ]
    return _build_catalog(products)


@pytest.fixture
def engine(sample_catalog: CatalogSnapshot) -> SearchEngine:
    return SearchEngine(sample_catalog, SynonymEngine())


def _make_request(
    query: str,
    filters: FilterState = FilterState(),
    sort: SortMode = SortMode.RELEVANCE,
    max_results: int = 500,
    version: int = 1,
) -> SearchRequest:
    return SearchRequest(
        session_id="test",
        request_version=1,
        catalog_version=version,
        query=query,
        filters=filters,
        sort_mode=sort,
        max_results=max_results,
    )


class TestSearchEngine:
    """Pruebas para el motor de búsqueda."""

    @pytest.mark.unit
    def test_exact_name_match(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("cuaderno"))
        names = {engine._catalog.products[i].name for i in result.product_indices}
        assert "CUADERNO 50 HOJAS NORMA" in names
        assert "CUADERNO ARGOLLADO 100 HOJAS" in names
        assert "BOLIGRAFO AZUL" not in names
        assert result.total_count == 2

    @pytest.mark.unit
    def test_prefix_match(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("cua"))
        names = {engine._catalog.products[i].name for i in result.product_indices}
        assert "CUADERNO 50 HOJAS NORMA" in names
        assert result.total_count >= 2

    @pytest.mark.unit
    def test_synonym_expand(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("esfero"))
        names = {engine._catalog.products[i].name for i in result.product_indices}
        assert any("BOLIGRAFO" in n for n in names)
        assert result.total_count >= 2

    @pytest.mark.unit
    def test_and_semantics(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("cuaderno norma"))
        names = {engine._catalog.products[i].name for i in result.product_indices}
        assert "CUADERNO 50 HOJAS NORMA" in names
        assert "CUADERNO ARGOLLADO 100 HOJAS" not in names

    @pytest.mark.unit
    def test_no_match(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("xyzzy_unknown"))
        assert result.total_count == 0
        assert len(result.product_indices) == 0

    @pytest.mark.unit
    def test_empty_query(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request(""))
        assert result.total_count == 10
        assert len(result.product_indices) == 10

    @pytest.mark.unit
    def test_whitespace_query(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("   "))
        assert result.total_count == 10

    @pytest.mark.unit
    def test_single_value_category_facet_is_hidden(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request(""))
        categories = [f for f in result.facets if f.id == "category"]
        assert categories == []

    @pytest.mark.unit
    def test_facet_stock(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request(""))
        stocks = [f for f in result.facets if f.id == "stock_state"]
        assert len(stocks) == 1
        pos = next(v for v in stocks[0].values if v.key == StockState.POSITIVE.value)
        assert pos.count == 10

    @pytest.mark.unit
    def test_max_results(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("", max_results=3))
        assert len(result.product_indices) == 3
        assert result.total_count == 10

    @pytest.mark.unit
    def test_sort_relevance(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("cuaderno"))
        assert len(result.product_indices) >= 2
        # Primer resultado debe tener mejor score
        first_name = engine._catalog.products[result.product_indices[0]].name
        assert "CUADERNO" in first_name

    @pytest.mark.unit
    def test_sort_name(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("", sort=SortMode.NAME))
        names = [engine._catalog.products[i].name for i in result.product_indices[:5]]
        assert names == sorted(names)

    @pytest.mark.unit
    def test_sort_price_asc(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("", sort=SortMode.PRICE_ASC))
        prices = [float(engine._catalog.products[i].price_sell) for i in result.product_indices]
        assert prices == sorted(prices)

    @pytest.mark.unit
    def test_filter_category(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("", filters=FilterState(categories=frozenset({"cat1"}))))
        assert result.total_count == 10

    @pytest.mark.unit
    def test_filter_category_nonexistent(self, engine: SearchEngine) -> None:
        result = engine.search(
            _make_request("", filters=FilterState(categories=frozenset({"cat_nonexistent"})))
        )
        assert result.total_count == 0

    @pytest.mark.unit
    def test_filter_stock_positive(self, engine: SearchEngine) -> None:
        result = engine.search(
            _make_request("", filters=FilterState(stock_states=frozenset({StockState.POSITIVE})))
        )
        assert result.total_count == 10

    @pytest.mark.unit
    def test_version_mismatch(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("cuaderno", version=999))
        assert result.total_count == 0
        assert result.elapsed_ms == 0.0

    @pytest.mark.unit
    def test_scoring_order(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("boligrafo"))
        names = [engine._catalog.products[i].name for i in result.product_indices]
        # "BOLIGRAFO AZUL" debe rankear sobre "BOLIGRAFO NEGRO PUNTA FINA"
        # porque "azul" tiene menos tokens no coincidentes
        assert "BOLIGRAFO AZUL" in names

    @pytest.mark.unit
    def test_search_by_code(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("code0000"))
        assert result.total_count >= 1

    @pytest.mark.unit
    def test_search_by_numeric_barcode_returns_only_matching_product(self) -> None:
        products = [
            _make_product("CUADERNO", code="7702111760837", reference="REF001", idx=0)[0],
            _make_product("BOLIGRAFO", code="7702111760844", reference="REF002", idx=1)[0],
        ]
        engine = SearchEngine(_build_catalog(products), SynonymEngine())

        result = engine.search(_make_request("7702111760837"))

        assert result.total_count == 1
        assert engine._catalog.products[result.product_indices[0]].code == "7702111760837"

    @pytest.mark.unit
    def test_search_by_short_numeric_product_code(self) -> None:
        products = [
            _make_product("RESALTADOR MINI", code="0542", reference="0542", idx=0)[0],
            _make_product("DELINEADOR", code="381", reference="381", idx=1)[0],
        ]
        engine = SearchEngine(_build_catalog(products), SynonymEngine())

        result = engine.search(_make_request("0542"))

        assert result.total_count == 1
        assert engine._catalog.products[result.product_indices[0]].code == "0542"

    @pytest.mark.unit
    def test_exact_numeric_code_does_not_include_longer_code_prefixes(self) -> None:
        products = [
            _make_product("DELINEADOR", code="381", reference="381", idx=0)[0],
            _make_product("DELINEADOR REPUESTO", code="3812", reference="3812", idx=1)[0],
        ]
        engine = SearchEngine(_build_catalog(products), SynonymEngine())

        result = engine.search(_make_request("381"))

        assert result.total_count == 1
        assert engine._catalog.products[result.product_indices[0]].code == "381"

    @pytest.mark.unit
    def test_search_by_numeric_reference_when_barcode_is_different(self) -> None:
        products = [
            _make_product(
                "MICROPUNTA NARANJA",
                code="4005401516156",
                reference="166156",
                idx=0,
            )[0],
            _make_product("MICROPUNTA AZUL", code="4005401516163", reference="166157", idx=1)[0],
        ]
        engine = SearchEngine(_build_catalog(products), SynonymEngine())

        result = engine.search(_make_request("166156"))

        assert result.total_count == 1
        assert engine._catalog.products[result.product_indices[0]].reference == "166156"

    @pytest.mark.unit
    def test_unknown_numeric_identifier_returns_no_products(self) -> None:
        products = [
            _make_product("CUADERNO", code="7702111760837", reference="REF001", idx=0)[0],
            _make_product("BOLIGRAFO", code="7702111760844", reference="REF002", idx=1)[0],
        ]
        engine = SearchEngine(_build_catalog(products), SynonymEngine())

        result = engine.search(_make_request("9999999999999"))

        assert result.total_count == 0

    @pytest.mark.unit
    def test_case_insensitive(self, engine: SearchEngine) -> None:
        result_upper = engine.search(_make_request("CUADERNO"))
        result_lower = engine.search(_make_request("cuaderno"))
        assert result_upper.product_indices == result_lower.product_indices

    @pytest.mark.unit
    def test_accent_insensitive(self, engine: SearchEngine) -> None:
        result_accent = engine.search(_make_request("BOLÍGRAFO"))
        result_noaccent = engine.search(_make_request("boligrafo"))
        assert result_accent.product_indices == result_noaccent.product_indices

    @pytest.mark.unit
    def test_search_no_request_version_change(self, engine: SearchEngine) -> None:
        r1 = engine.search(_make_request("cinta"))
        r2 = engine.search(_make_request("cinta"))
        assert r1.request_version == r2.request_version
        assert r1.product_indices == r2.product_indices


class TestSearchEnginePerformance:
    """Benchmarks de búsqueda."""

    @pytest.mark.performance
    def test_search_latency(self, engine: SearchEngine) -> None:
        result = engine.search(_make_request("cuaderno"))
        assert result.elapsed_ms < 100
        assert result.total_count >= 2

    @pytest.mark.performance
    def test_sequential_queries(self, engine: SearchEngine) -> None:
        queries = ["cuaderno", "boligrafo", "marcador", "cinta", "lapiz", "post-it"]
        t0 = time.perf_counter()
        for q in queries:
            engine.search(_make_request(q))
        total = (time.perf_counter() - t0) * 1000
        avg = total / len(queries)
        print(f"  6 queries: {total:.1f}ms total, {avg:.1f}ms avg")
        assert avg < 20


class TestSearchEngineFilters:
    """Pruebas de filtros combinados."""

    @pytest.fixture
    def multi_catalog(self) -> CatalogSnapshot:
        products: List[Product] = [
            _make_product("CUADERNO 50H", category_id="cat1", price="5.00", stock="10", idx=0)[0],
            _make_product("BOLIGRAFO AZUL", category_id="cat1", price="2.00", stock="0", idx=1)[0],
            _make_product("MARCADOR NEGRO", category_id="cat2", price="8.00", stock="-5", idx=2)[0],
            _make_product("RESALTADOR AMARILLO", category_id="cat2", price="6.00", stock="20", idx=3)[0],
            _make_product("LAPIZ HB", category_id="cat1", price="1.00", stock="100", idx=4)[0],
        ]
        return _build_catalog(products)

    @pytest.fixture
    def multi_engine(self, multi_catalog: CatalogSnapshot) -> SearchEngine:
        return SearchEngine(multi_catalog, SynonymEngine())

    @pytest.mark.unit
    def test_filter_category_only(self, multi_engine: SearchEngine) -> None:
        result = multi_engine.search(
            _make_request("", filters=FilterState(categories=frozenset({"cat1"})))
        )
        assert result.total_count == 3

    @pytest.mark.unit
    def test_filter_stock_zero(self, multi_engine: SearchEngine) -> None:
        result = multi_engine.search(
            _make_request("", filters=FilterState(stock_states=frozenset({StockState.ZERO})))
        )
        assert result.total_count == 1
        assert "CERO" in {
            multi_engine._catalog.products[i].stock_state for i in result.product_indices
        }

    @pytest.mark.unit
    def test_filter_stock_positive_and_category(self, multi_engine: SearchEngine) -> None:
        result = multi_engine.search(
            _make_request(
                "",
                filters=FilterState(
                    categories=frozenset({"cat1"}),
                    stock_states=frozenset({StockState.POSITIVE}),
                ),
            )
        )
        # cat1 + stock positive: cuaderno(10), lapiz(100) = 2
        assert result.total_count == 2

    @pytest.mark.unit
    def test_filter_price_range(self, multi_engine: SearchEngine) -> None:
        result = multi_engine.search(
            _make_request("", filters=FilterState(price_range=PriceRange(min_price=Decimal("3.00"))))
        )
        names = {multi_engine._catalog.products[i].name for i in result.product_indices}
        assert "BOLIGRAFO AZUL" not in names  # 2.00
        assert "LAPIZ HB" not in names  # 1.00

    @pytest.mark.unit
    def test_filter_combined_with_query(self, multi_engine: SearchEngine) -> None:
        result = multi_engine.search(
            _make_request(
                "cuaderno",
                filters=FilterState(categories=frozenset({"cat1"})),
            )
        )
        assert result.total_count == 1
        name = multi_engine._catalog.products[result.product_indices[0]].name
        assert name == "CUADERNO 50H"
