"""Regresiones de filtros de precio, stock y facetas útiles."""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import List

import pytest
from consulta_productos.domain.catalog import CatalogBuilder
from consulta_productos.domain.product import Product
from consulta_productos.domain.search_query import (
    FilterState,
    PriceField,
    PriceFilter,
    PriceOperator,
    SearchRequest,
    StockState,
)
from consulta_productos.search.engine import SearchEngine
from consulta_productos.search.synonyms import SynonymEngine


def _product(
    idx: int,
    *,
    price_buy: str,
    price_sell: str,
    stock: str,
    uom_id: str = "each",
    uom_name: str = "Each",
    is_bundle: bool = False,
) -> Product:
    name = f"PRODUCTO {idx}"
    return Product(
        id=str(idx),
        reference=f"R{idx}",
        code=f"C{idx}",
        codetype=None,
        name=name,
        price_buy=Decimal(price_buy),
        price_sell=Decimal(price_sell),
        category_id="cat",
        category_name="Categoría",
        supplier_id="sup",
        supplier_name="Proveedor",
        uom_id=uom_id,
        uom_name=uom_name,
        stock_total=Decimal(stock),
        is_service=False,
        is_scale=False,
        is_composite=False,
        is_bundle=is_bundle,
        bundle_component_count=2 if is_bundle else 0,
        texttip="",
        memo_date=None,
        search_text=name.lower(),
        name_tokens=tuple(name.lower().split()),
        search_tokens=tuple(name.lower().split()),
    )


def _engine(products: List[Product]) -> SearchEngine:
    builder = CatalogBuilder(1)
    for product in products:
        builder.add_product(product)
    return SearchEngine(builder.build(), SynonymEngine())


def _request(filters: FilterState) -> SearchRequest:
    return SearchRequest(
        session_id="s",
        request_version=1,
        catalog_version=1,
        query="",
        filters=filters,
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("operator", "expected_ids"),
    [
        (PriceOperator.LESS_THAN, {"1"}),
        (PriceOperator.LESS_THAN_OR_EQUAL, {"1", "2"}),
        (PriceOperator.EQUAL, {"2"}),
        (PriceOperator.GREATER_THAN_OR_EQUAL, {"2", "3"}),
        (PriceOperator.GREATER_THAN, {"3"}),
    ],
)
def test_sell_price_comparison_operators(operator: PriceOperator, expected_ids: set[str]) -> None:
    engine = _engine([
        _product(1, price_buy="50", price_sell="100", stock="1"),
        _product(2, price_buy="100", price_sell="200", stock="0"),
        _product(3, price_buy="150", price_sell="300", stock="-1"),
    ])
    filters = FilterState(
        price_filter=PriceFilter(
            field=PriceField.SELL,
            operator=operator,
            value=Decimal("200"),
        )
    )
    result = engine.search(_request(filters))
    ids = {engine._catalog.products[i].id for i in result.product_indices}
    assert ids == expected_ids


@pytest.mark.unit
def test_buy_price_filter_uses_purchase_price_not_sale_price() -> None:
    engine = _engine([
        _product(1, price_buy="50", price_sell="1000", stock="1"),
        _product(2, price_buy="500", price_sell="100", stock="1"),
    ])
    filters = FilterState(
        price_filter=PriceFilter(
            field=PriceField.BUY,
            operator=PriceOperator.LESS_THAN,
            value=Decimal("100"),
        )
    )
    result = engine.search(_request(filters))
    assert [engine._catalog.products[i].id for i in result.product_indices] == ["1"]


@pytest.mark.unit
def test_stock_facet_uses_ids_understood_by_filter_state() -> None:
    engine = _engine([
        _product(1, price_buy="1", price_sell="1", stock="1"),
        _product(2, price_buy="1", price_sell="1", stock="0"),
        _product(3, price_buy="1", price_sell="1", stock="-1"),
    ])
    result = engine.search(_request(FilterState()))
    stock = next(facet for facet in result.facets if facet.id == "stock_state")
    assert {value.key for value in stock.values} == {state.value for state in StockState}


@pytest.mark.unit
def test_single_value_uom_and_product_type_facets_are_hidden() -> None:
    engine = _engine([
        _product(1, price_buy="1", price_sell="1", stock="1"),
        _product(2, price_buy="1", price_sell="1", stock="1"),
    ])
    result = engine.search(_request(FilterState()))
    ids = {facet.id for facet in result.facets}
    assert "uom" not in ids
    assert "product_type" not in ids


@pytest.mark.unit
def test_bundle_makes_product_type_facet_useful() -> None:
    engine = _engine([
        _product(1, price_buy="1", price_sell="1", stock="1"),
        _product(2, price_buy="1", price_sell="1", stock="1", is_bundle=True),
    ])
    result = engine.search(_request(FilterState()))
    facet = next(item for item in result.facets if item.id == "product_type")
    assert {value.label for value in facet.values} == {"Producto", "Combo"}


@pytest.mark.unit
def test_base_dialog_uses_pyqt5_constants_without_duplicate_calls() -> None:
    source = Path("src/consulta_productos/ui/dialogs/base_dialog.py").read_text(encoding="utf-8")
    assert "Qt.WidgetAttribute" not in source
    assert source.count("self.setWindowFlags(") == 1
    assert source.count("self.setAttribute(") == 1


@pytest.mark.unit
def test_repository_maps_purchase_price_and_bundle_membership() -> None:
    from consulta_productos.database.product_repository import BUNDLE_QUERY, ProductRepository

    assert "product_bundle AS product_id" in BUNDLE_QUERY

    class FakeConnection:
        def __init__(self) -> None:
            self.calls = 0

        def execute(self, query: str, params: object = None) -> list[dict[str, object]]:
            self.calls += 1
            if "FROM products_bundle" in query:
                return [{"product_id": "1", "component_count": 3}]
            return [{
                "id": "1",
                "reference": "R1",
                "code": "C1",
                "codetype": None,
                "name": "COMBO ESCOLAR",
                "price_buy": "12500",
                "price_sell": "18000",
                "category_id": "cat",
                "category_name": "Combos",
                "supplier_id": "sup",
                "supplier_name": "Proveedor",
                "uom_id": "0",
                "uom_name": "Each",
                "isservice": 0,
                "isscale": 0,
                "iscom": 0,
                "texttip": "",
                "memodate": None,
                "stock_total": "2",
            }]

    products = ProductRepository(FakeConnection()).load_all()  # type: ignore[arg-type]
    assert products[0].price_buy == Decimal("12500")
    assert products[0].is_bundle is True
    assert products[0].bundle_component_count == 3
    assert products[0].product_type_label == "Combo"


@pytest.mark.unit
def test_active_single_value_facets_remain_available_to_clear() -> None:
    engine = _engine([
        _product(1, price_buy="1", price_sell="1", stock="1"),
        _product(2, price_buy="1", price_sell="1", stock="1"),
    ])
    filters = FilterState(
        uoms=frozenset({"each"}),
        product_types=frozenset({"Producto"}),
    )
    result = engine.search(_request(filters))
    ids = {facet.id for facet in result.facets}
    assert "uom" in ids
    assert "product_type" in ids


@pytest.mark.unit
def test_multiselect_facet_keeps_unselected_values_available() -> None:
    products = [
        _product(1, price_buy="1", price_sell="1", stock="1"),
        _product(2, price_buy="1", price_sell="1", stock="1"),
    ]
    products[1] = Product(
        **{
            **products[1].__dict__,
            "category_id": "cat2",
            "category_name": "Categoría 2",
        }
    )
    engine = _engine(products)
    result = engine.search(
        _request(FilterState(categories=frozenset({"cat"})))
    )
    facet = next(item for item in result.facets if item.id == "category")
    values = {value.key: value for value in facet.values}
    assert set(values) == {"cat", "cat2"}
    assert values["cat"].selected is True
    assert values["cat2"].selected is False


@pytest.mark.unit
def test_facets_remain_available_when_active_filter_has_zero_results() -> None:
    engine = _engine([
        _product(1, price_buy="1", price_sell="1", stock="1"),
        _product(2, price_buy="1", price_sell="1", stock="1"),
    ])
    result = engine.search(
        _request(FilterState(categories=frozenset({"missing"})))
    )
    assert result.total_count == 0
    facet = next(item for item in result.facets if item.id == "category")
    values = {value.key: value for value in facet.values}
    assert values["missing"].count == 0
    assert values["missing"].selected is True
    assert "cat" in values
