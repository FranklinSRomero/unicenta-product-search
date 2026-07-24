"""Repositorio de productos - carga desde MariaDB a modelos de dominio."""
from __future__ import annotations

from dataclasses import replace
from logging import getLogger
from typing import Any, Dict, List, Tuple

from consulta_productos.database.connection import DatabaseConnection
from consulta_productos.database.row_mapping import (
    mysql_bit_to_bool,
    mysql_datetime,
    mysql_decimal,
    mysql_str,
)
from consulta_productos.domain.catalog import CatalogBuilder, CatalogSnapshot
from consulta_productos.domain.product import Product
from consulta_productos.search.normalization import normalize
from consulta_productos.search.tokenization import tokenize

logger = getLogger(__name__)


CATALOG_QUERY = """
    SELECT
        p.id,
        p.reference,
        p.code,
        p.codetype,
        p.name,
        p.pricebuy AS price_buy,
        p.pricesell AS price_sell,
        p.category AS category_id,
        c.name AS category_name,
        p.supplier AS supplier_id,
        s.name AS supplier_name,
        p.uom AS uom_id,
        um.name AS uom_name,
        p.isservice,
        p.isscale,
        p.iscom,
        p.texttip,
        p.memodate,
        COALESCE(SUM(sc.units), 0) AS stock_total
    FROM products p
    LEFT JOIN categories c ON c.id = p.category
    LEFT JOIN suppliers s ON s.id = p.supplier
    LEFT JOIN uom um ON um.id = p.uom
    LEFT JOIN stockcurrent sc ON sc.product = p.id AND sc.location = %s
    GROUP BY p.id
    ORDER BY p.name
"""


BUNDLE_QUERY = """
    SELECT
        product_bundle AS product_id,
        COUNT(*) AS component_count
    FROM products_bundle
    GROUP BY product_bundle
"""


class ProductRepository:
    """Carga productos desde MariaDB y los convierte a modelos de dominio."""

    def __init__(self, connection: DatabaseConnection, location_id: str = "0") -> None:
        self._connection = connection
        self._location_id = location_id

    def load_all(self) -> Tuple[Product, ...]:
        """Cargar todos los productos desde la BD."""
        logger.info("Cargando catalogo desde BD (location=%s)...", self._location_id)
        rows = self._connection.execute(CATALOG_QUERY, (self._location_id,))
        products = [self._row_to_product(r) for r in rows]

        # uniCenta representa los combos en products_bundle, no mediante iscom.
        # La consulta se mantiene separada para no multiplicar filas ni stock.
        try:
            bundle_rows = self._connection.execute(BUNDLE_QUERY)
            bundle_counts = {
                mysql_str(row.get("product_id")): int(row.get("component_count") or 0)
                for row in bundle_rows
            }
            products = [
                replace(
                    product,
                    is_bundle=product.id in bundle_counts,
                    bundle_component_count=bundle_counts.get(product.id, 0),
                )
                for product in products
            ]
        except Exception as exc:
            logger.warning("No se pudo consultar products_bundle: %s", exc)

        result = tuple(products)
        logger.info("Catalogo cargado: %d productos", len(result))
        return result

    def build_catalog(self, version: int) -> CatalogSnapshot:
        """Cargar y construir CatalogSnapshot completo."""
        products = self.load_all()
        builder = CatalogBuilder(version)
        for product in products:
            builder.add_product(product)
        return builder.build()

    def _row_to_product(self, row: Dict[str, Any]) -> Product:
        """Convertir fila de BD a modelo Product."""
        return row_to_product(row)


def row_to_product(row: Dict[str, Any]) -> Product:
    """Convertir fila de BD a modelo Product (función de módulo reutilizable)."""
    name = mysql_str(row.get("name", ""))
    search_text = _build_search_text(row)
    search_tokens = tokenize(search_text)
    name_tokens = tokenize(name)

    return Product(
        id=mysql_str(row.get("id", "")),
        reference=mysql_str(row.get("reference", "")),
        code=mysql_str(row.get("code", "")),
        codetype=mysql_str(row.get("codetype")) or None,
        name=name,
        price_sell=mysql_decimal(row.get("price_sell")),
        price_buy=mysql_decimal(row.get("price_buy")),
        category_id=mysql_str(row.get("category_id", "")),
        category_name=mysql_str(row.get("category_name", "")),
        supplier_id=mysql_str(row.get("supplier_id")) or None,
        supplier_name=mysql_str(row.get("supplier_name", "")),
        uom_id=mysql_str(row.get("uom_id")) or None,
        uom_name=mysql_str(row.get("uom_name", "")),
        stock_total=mysql_decimal(row.get("stock_total")),
        is_service=mysql_bit_to_bool(row.get("isservice")),
        is_scale=mysql_bit_to_bool(row.get("isscale")),
        is_composite=mysql_bit_to_bool(row.get("iscom")),
        texttip=mysql_str(row.get("texttip", "")),
        memo_date=mysql_datetime(row.get("memodate")),
        search_text=search_text,
        name_tokens=name_tokens,
        search_tokens=search_tokens,
    )


def _build_search_text(row: Dict[str, Any]) -> str:
    """Construir texto de búsqueda combinando campos relevantes."""
    parts: List[str] = []
    for key in ("name", "reference", "code", "category_name", "supplier_name", "texttip"):
        val = row.get(key)
        if val is not None:
            parts.append(normalize(mysql_str(val)))
    return " ".join(p for p in parts if p)
