"""Benchmarks de rendimiento para construcción de catálogo e índices."""
from __future__ import annotations

import time
from typing import Any, Dict, Tuple

import pytest
from consulta_productos.database.product_repository import row_to_product
from consulta_productos.domain.catalog import CatalogBuilder

from tests.fixtures.sample_products import SAMPLE_ROWS


class TestCatalogBuildPerformance:
    """Benchmark: construcción de catálogo e índices."""

    @pytest.fixture
    def sample_rows_x10(self) -> Tuple[Dict[str, Any], ...]:
        """7 filas × 10 = 70 productos."""
        return tuple(SAMPLE_ROWS * 10)

    @pytest.fixture
    def sample_rows_x100(self) -> Tuple[Dict[str, Any], ...]:
        """7 filas × 100 = 700 productos."""
        return tuple(SAMPLE_ROWS * 100)

    @pytest.fixture
    def sample_rows_x1000(self) -> Tuple[Dict[str, Any], ...]:
        """7 filas × 1000 = 7.000 productos (similar a BD real)."""
        return tuple(SAMPLE_ROWS * 1000)

    @pytest.mark.performance
    def test_build_7_products(self) -> None:
        products = [row_to_product(r) for r in SAMPLE_ROWS]
        builder = CatalogBuilder(1)
        t0 = time.perf_counter()
        for p in products:
            builder.add_product(p)
        catalog = builder.build()
        t = time.perf_counter() - t0
        print(f"  7 productos: {t * 1000:.2f}ms, tokens={len(catalog.token_index)}, idx=by_code={len(catalog.products_by_code)}")
        assert catalog.count == 7

    @pytest.mark.performance
    def test_build_70_products(self, sample_rows_x10: Tuple[Dict[str, Any], ...]) -> None:
        products = [row_to_product(r) for r in sample_rows_x10]
        builder = CatalogBuilder(2)
        t0 = time.perf_counter()
        for p in products:
            builder.add_product(p)
        catalog = builder.build()
        t = time.perf_counter() - t0
        print(f"  70 productos: {t * 1000:.2f}ms, tokens={len(catalog.token_index)}")
        assert catalog.count == 70

    @pytest.mark.performance
    def test_build_700_products(self, sample_rows_x100: Tuple[Dict[str, Any], ...]) -> None:
        products = [row_to_product(r) for r in sample_rows_x100]
        builder = CatalogBuilder(3)
        t0 = time.perf_counter()
        for p in products:
            builder.add_product(p)
        catalog = builder.build()
        t = time.perf_counter() - t0
        print(f"  700 productos: {t * 1000:.2f}ms, tokens={len(catalog.token_index)}")
        assert catalog.count == 700

    @pytest.mark.performance
    def test_build_7000_products(self, sample_rows_x1000: Tuple[Dict[str, Any], ...]) -> None:
        """Benchmark escalado a ~7.000 productos (similar a BD real)."""
        products = [row_to_product(r) for r in sample_rows_x1000]
        builder = CatalogBuilder(4)
        t0 = time.perf_counter()
        for p in products:
            builder.add_product(p)
        catalog = builder.build()
        t = time.perf_counter() - t0
        print(f"  7.000 productos: {t * 1000:.2f}ms")
        print(f"    Token index size: {len(catalog.token_index)}")
        print(f"    Category index size: {len(catalog.category_index)}")
        print(f"    Supplier index size: {len(catalog.supplier_index)}")
        print(f"    Vocabulary size: {len(catalog.vocabulary)}")
        assert catalog.count == 7000
        # Objetivo: < 200ms para 7.000 productos
        assert t < 0.5, f"Took {t:.2f}s, expected < 0.5s"


class TestSearchModulePerformance:
    """Benchmark: operaciones de búsqueda individuales."""

    @pytest.mark.performance
    def test_normalize_1000_words(self) -> None:
        from consulta_productos.search.normalization import normalize
        words = ["CUADERNO", "BOLÍGRAFO", "LÁPIZ", "MARCADOR PERMANENTE NEGRO",
                 "RESALTADOR", "ARCHIVADOR", "CINTA ADHESIVA", "POST-IT",
                 "PAPEL BOND", "CLIPS METÁLICOS"] * 100
        t0 = time.perf_counter()
        for w in words:
            normalize(w)
        t = time.perf_counter() - t0
        print(f"  Normalize 1000 words: {t * 1000:.2f}ms")
        assert t < 0.2

    @pytest.mark.performance
    def test_synonym_expand(self) -> None:
        from consulta_productos.search.synonyms import SynonymEngine
        engine = SynonymEngine()
        words = ["esfero", "boligrafo", "lapicero", "pegante", "cuaderno",
                 "resaltador", "cinta", "post-it", "tijeras", "regla"] * 100
        t0 = time.perf_counter()
        for w in words:
            engine.expand(w)
        t = time.perf_counter() - t0
        print(f"  Synonym expand 1000 words: {t * 1000:.2f}ms")
        assert t < 0.2
