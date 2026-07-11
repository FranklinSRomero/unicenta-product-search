"""Datos de productos simulados para pruebas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from consulta_productos.database.product_repository import row_to_product
from consulta_productos.domain.catalog import CatalogBuilder, CatalogSnapshot
from consulta_productos.domain.product import Product

SAMPLE_ROWS: List[Dict[str, Any]] = [
    {
        "id": "001",
        "reference": "REF001",
        "code": "7702111760837",
        "codetype": "EAN13",
        "name": "CUADERNO 50 HOJAS NORMA IMAGENES",
        "price_sell": 12500.0,
        "category_id": "CAT001",
        "category_name": "CUADERNOS",
        "supplier_id": "SUP001",
        "supplier_name": "NORMA",
        "uom_id": "UOM001",
        "uom_name": "Unidad",
        "isservice": False,
        "isscale": False,
        "iscom": False,
        "texttip": "Cuaderno 50 hojas, tapa dura, cuadriculado",
        "memodate": datetime(2024, 1, 15),
        "stock_total": 150.0,
    },
    {
        "id": "002",
        "reference": "REF002",
        "code": "7702111760844",
        "codetype": "EAN13",
        "name": "CUADERNO 100 HOJAS NORMA IMAGENES",
        "price_sell": 18500.0,
        "category_id": "CAT001",
        "category_name": "CUADERNOS",
        "supplier_id": "SUP001",
        "supplier_name": "NORMA",
        "uom_id": "UOM001",
        "uom_name": "Unidad",
        "isservice": False,
        "isscale": False,
        "iscom": False,
        "texttip": "",
        "memodate": None,
        "stock_total": 85.0,
    },
    {
        "id": "003",
        "reference": "0542",
        "code": "0542",
        "codetype": "REFERENCE",
        "name": "RESALTADOR MINI",
        "price_sell": 9800.0,
        "category_id": "CAT002",
        "category_name": "RESALTADORES",
        "supplier_id": "SUP002",
        "supplier_name": "ALCIDE CC COSMOS",
        "uom_id": "UOM001",
        "uom_name": "Unidad",
        "isservice": False,
        "isscale": False,
        "iscom": False,
        "texttip": "",
        "memodate": None,
        "stock_total": -8.0,
    },
    {
        "id": "004",
        "reference": "381",
        "code": "381",
        "codetype": "REFERENCE",
        "name": "DELINIADOR PUNTA PINCEL",
        "price_sell": 8000.0,
        "category_id": "CAT003",
        "category_name": "DELINEADORES",
        "supplier_id": "SUP002",
        "supplier_name": "ALCIDE CC COSMOS",
        "uom_id": "UOM001",
        "uom_name": "Unidad",
        "isservice": False,
        "isscale": False,
        "iscom": False,
        "texttip": "",
        "memodate": None,
        "stock_total": 0.0,
    },
    {
        "id": "005",
        "reference": "166156",
        "code": "4005401516156",
        "codetype": "EAN13",
        "name": "MICROPUNTA FABER CASTELL NARANJA",
        "price_sell": 2400.0,
        "category_id": "CAT004",
        "category_name": "MARCADORES",
        "supplier_id": "SUP003",
        "supplier_name": "ARTESANIAS VINCI",
        "uom_id": "UOM001",
        "uom_name": "Unidad",
        "isservice": True,
        "isscale": False,
        "iscom": False,
        "texttip": "Micro punta 0.4mm color naranja",
        "memodate": datetime(2024, 3, 10),
        "stock_total": 42.0,
    },
    {
        "id": "006",
        "reference": "",
        "code": "",
        "codetype": None,
        "name": "BORRADOR NATA",
        "price_sell": 1200.0,
        "category_id": "CAT005",
        "category_name": "BORRADORES",
        "supplier_id": None,
        "supplier_name": "",
        "uom_id": None,
        "uom_name": "",
        "isservice": False,
        "isscale": True,
        "iscom": False,
        "texttip": "",
        "memodate": None,
        "stock_total": -2.0,
    },
    {
        "id": "007",
        "reference": "KIT-001",
        "code": "7709999999999",
        "codetype": "EAN13",
        "name": "KIT ESCOLAR COMPLETO",
        "price_sell": 55000.0,
        "category_id": "CAT006",
        "category_name": "KITS",
        "supplier_id": "SUP004",
        "supplier_name": "PROVEEDOR GENERAL",
        "uom_id": "UOM001",
        "uom_name": "Unidad",
        "isservice": False,
        "isscale": False,
        "iscom": True,
        "texttip": "Kit que incluye cuadernos, lapices y colores",
        "memodate": None,
        "stock_total": 25.0,
    },
]


def build_sample_products() -> List[Product]:
    """Construir lista de productos desde datos simulados."""
    return [row_to_product(r) for r in SAMPLE_ROWS]


def build_sample_catalog(version: int = 1) -> CatalogSnapshot:
    """Construir CatalogSnapshot desde datos simulados."""
    builder = CatalogBuilder(version)
    for row in SAMPLE_ROWS:
        product = row_to_product(row)
        builder.add_product(product)
    return builder.build()
