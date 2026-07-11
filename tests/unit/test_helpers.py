"""Pruebas unitarias para tests/helpers.py."""
from __future__ import annotations

from typing import Any, List

import pytest
from consulta_productos.domain.product import Product
from tests.helpers import (
    assert_immutable,
    build_catalog,
    mock_db_factory,
)


class TestBuildCatalog:
    """Pruebas para build_catalog()."""

    @pytest.mark.unit
    def test_build_empty(self) -> None:
        """build_catalog sin argumentos debe crear catálogo vacío."""
        catalog = build_catalog()
        assert catalog.count == 0
        assert catalog.version == 1

    @pytest.mark.unit
    def test_build_with_products(self) -> None:
        """build_catalog con productos debe poblarlo."""
        from decimal import Decimal

        product = Product(
            id="p001",
            reference="REF001",
            code="7700000000001",
            codetype="EAN13",
            name="TEST PRODUCT",
            price_sell=Decimal("10.50"),
            category_id="CAT001",
            category_name="Test",
            supplier_id="SUP001",
            supplier_name="Test Supplier",
            uom_id="UOM001",
            uom_name="Unidad",
            stock_total=Decimal("100"),
            is_service=False,
            is_scale=False,
            is_composite=False,
            texttip="Test product",
            memo_date=None,
            search_text="test product",
            name_tokens=("TEST", "PRODUCT"),
            search_tokens=("test", "product"),
        )
        catalog = build_catalog(product)
        assert catalog.count == 1
        p = catalog.get_product(0)
        assert p is not None
        assert p.id == "p001"
        assert "test" in catalog.token_index

    @pytest.mark.unit
    def test_build_multiple_products(self) -> None:
        """build_catalog con múltiples productos debe incluirlos todos."""
        from decimal import Decimal

        def _make(idx: int) -> Product:
            return Product(
                id=f"p{idx:04d}",
                reference=f"REF{idx:04d}",
                code=f"CODE{idx:04d}",
                codetype="REFERENCE",
                name=f"PRODUCT {idx}",
                price_sell=Decimal(str(idx * 10)),
                category_id="CAT001",
                category_name="Test",
                supplier_id=None,
                supplier_name="",
                uom_id=None,
                uom_name="",
                stock_total=Decimal(str(idx * 5)),
                is_service=False,
                is_scale=False,
                is_composite=False,
                texttip="",
                memo_date=None,
                search_text=f"product {idx}",
                name_tokens=(f"PRODUCT", f"{idx}"),
                search_tokens=("product", str(idx)),
            )

        products = [_make(i) for i in range(5)]
        catalog = build_catalog(*products)
        assert catalog.count == 5
        for i in range(5):
            assert catalog.get_product_by_id(f"p{i:04d}") is not None


class TestAssertImmutable:
    """Pruebas para assert_immutable()."""

    @pytest.mark.unit
    def test_frozenset_immutable(self) -> None:
        """assert_immutable debe pasar para frozenset."""
        assert_immutable(frozenset({1, 2, 3}))

    @pytest.mark.unit
    def test_tuple_immutable(self) -> None:
        """assert_immutable debe pasar para tuple."""
        assert_immutable((1, 2, 3))

    @pytest.mark.unit
    def test_str_immutable(self) -> None:
        """assert_immutable debe pasar para str."""
        assert_immutable("hello")

    @pytest.mark.unit
    def test_set_raises(self) -> None:
        """assert_immutable debe fallar para set."""
        with pytest.raises(AssertionError):
            assert_immutable({1, 2, 3})

    @pytest.mark.unit
    def test_list_raises(self) -> None:
        """assert_immutable debe fallar para list."""
        with pytest.raises(AssertionError):
            assert_immutable([1, 2, 3])

    @pytest.mark.unit
    def test_dict_raises(self) -> None:
        """assert_immutable debe fallar para dict."""
        with pytest.raises(AssertionError):
            assert_immutable({"a": 1})


class TestMockDbFactory:
    """Pruebas para mock_db_factory()."""

    @pytest.mark.unit
    def test_default_mock(self) -> None:
        """mock_db_factory debe crear mock con defaults."""
        mock = mock_db_factory()
        assert mock.test_connection() is True
        assert mock.execute() == []
        assert mock.execute_one() is None

    @pytest.mark.unit
    def test_custom_config(self) -> None:
        """mock_db_factory debe aceptar config host override."""
        mock = mock_db_factory(host="customhost", port=3307)
        assert mock.config.host == "customhost"
        assert mock.config.port == 3307

    @pytest.mark.unit
    def test_custom_data(self) -> None:
        """mock_db_factory debe aceptar datos simulados."""
        mock = mock_db_factory(execute_return=[{"id": 1}])
        assert mock.execute() == [{"id": 1}]

    @pytest.mark.unit
    def test_connection_failure(self) -> None:
        """mock_db_factory debe permitir simular fallo."""
        mock = mock_db_factory(test_connection_return=False)
        assert mock.test_connection() is False
