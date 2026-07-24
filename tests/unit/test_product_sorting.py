"""Pruebas de ordenamiento de productos independientes de la interfaz Qt."""
from __future__ import annotations

from decimal import Decimal
from typing import List

import pytest
from consulta_productos.domain.product import Product
from consulta_productos.domain.product_sort import ProductSortState, sort_products


def _product(
    product_id: str,
    name: str,
    price_sell: str,
    stock: str,
    *,
    price_buy: str = "0",
    code: str = "",
) -> Product:
    return Product(
        id=product_id,
        reference=f"REF-{product_id}",
        code=code,
        codetype=None,
        name=name,
        price_sell=Decimal(price_sell),
        price_buy=Decimal(price_buy),
        category_id="CAT",
        category_name="Categoría",
        supplier_id=None,
        supplier_name="",
        uom_id=None,
        uom_name="",
        stock_total=Decimal(stock),
        is_service=False,
        is_scale=False,
        is_composite=False,
        texttip="",
        memo_date=None,
        search_text=name,
        name_tokens=tuple(name.lower().split()),
        search_tokens=tuple(name.lower().split()),
    )


@pytest.fixture
def products() -> List[Product]:
    return [
        _product("1", "Zapato", "10000", "3", price_buy="6000", code="003"),
        _product("2", "árbol", "30000", "1", price_buy="25000", code="001"),
        _product("3", "balón", "20000", "8", price_buy="12000", code="002"),
    ]


def test_default_sort_is_name_a_to_z(products: List[Product]) -> None:
    ordered = sort_products(products, ProductSortState())

    assert [product.name for product in ordered] == ["árbol", "balón", "Zapato"]


def test_price_sell_first_column_click_defaults_to_highest_first(products: List[Product]) -> None:
    state = ProductSortState().next_for("price_sell")
    ordered = sort_products(products, state)

    assert state.descending is True
    assert [product.price_sell for product in ordered] == [
        Decimal("30000"),
        Decimal("20000"),
        Decimal("10000"),
    ]


def test_second_click_on_same_column_reverses_order(products: List[Product]) -> None:
    descending = ProductSortState().next_for("price_sell")
    ascending = descending.next_for("price_sell")
    ordered = sort_products(products, ascending)

    assert ascending.descending is False
    assert [product.price_sell for product in ordered] == [
        Decimal("10000"),
        Decimal("20000"),
        Decimal("30000"),
    ]


def test_stock_sort_uses_numeric_values(products: List[Product]) -> None:
    ordered = sort_products(products, ProductSortState(key="stock_total", descending=True))

    assert [product.stock_total for product in ordered] == [
        Decimal("8"),
        Decimal("3"),
        Decimal("1"),
    ]


def test_switching_to_text_column_defaults_to_ascending(products: List[Product]) -> None:
    state = ProductSortState(key="price_sell", descending=True).next_for("code")
    ordered = sort_products(products, state)

    assert state.descending is False
    assert [product.code for product in ordered] == ["001", "002", "003"]

@pytest.mark.parametrize(
    "key",
    [
        "code",
        "reference",
        "name",
        "price_sell",
        "price_buy",
        "stock_total",
        "uom_name",
        "product_type",
        "category_name",
        "supplier_name",
    ],
)
def test_every_table_column_has_a_sort_strategy(
    products: List[Product],
    key: str,
) -> None:
    ordered = sort_products(products, ProductSortState(key=key))

    assert sorted(product.id for product in ordered) == ["1", "2", "3"]


def test_purchase_price_also_defaults_to_highest_first(products: List[Product]) -> None:
    state = ProductSortState().next_for("price_buy")
    ordered = sort_products(products, state)

    assert state.descending is True
    assert [product.price_buy for product in ordered] == [
        Decimal("25000"),
        Decimal("12000"),
        Decimal("6000"),
    ]
