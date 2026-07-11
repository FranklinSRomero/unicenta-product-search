"""Ejecutar casos de prueba de búsqueda contra BD real."""
from __future__ import annotations

import json

from consulta_productos.config import DatabaseConfig
from consulta_productos.database import DatabaseConnection, ProductRepository
from consulta_productos.domain.search_query import FilterState, SearchRequest
from consulta_productos.search.abbrev import AbbreviationExpander
from consulta_productos.search.engine import SearchEngine
from consulta_productos.search.protector import ProtectedPatternMatcher
from consulta_productos.search.ranking import RankingPolicy
from consulta_productos.search.spelling import SpellingAliasEngine
from consulta_productos.search.stopwords import StopwordFilter
from consulta_productos.search.synonyms import SynonymEngine
from consulta_productos.search.use_cases import UseCaseEngine

TEST_CASES_PATH = "/home/steven/dev/frank/product-search/catalog_search_resources/catalog_search_resources/tests/search_test_cases.json"

PASS = 0
FAIL = 0


def main() -> None:
    global PASS, FAIL

    config = DatabaseConfig(
        host="localhost", port=3306, user="unicenta",
        password="local-development-password", database="unicentica",
    )
    conn = DatabaseConnection(config)
    repo = ProductRepository(conn, location_id="0")
    catalog = repo.build_catalog(version=1)
    print(f"Catalog: {catalog.count} products")

    engine = SearchEngine(
        catalog=catalog,
        synonyms=SynonymEngine(),
        spelling=SpellingAliasEngine(),
        abbrev=AbbreviationExpander(),
        stopwords=StopwordFilter(),
        use_cases=UseCaseEngine(),
        ranking=RankingPolicy(),
        protector=ProtectedPatternMatcher(),
    )

    with open(TEST_CASES_PATH, encoding="utf-8") as f:
        cases = json.load(f).get("cases", [])

    print(f"Test cases: {len(cases)}\n")

    for case in cases:
        query = case["query"]
        expected_terms = [t.lower() for t in case.get("expected_terms", [])]
        max_rank = case.get("max_rank", 10)

        req = SearchRequest(
            session_id="test",
            request_version=1,
            catalog_version=1,
            query=query,
            filters=FilterState(),
            max_results=max_rank,
        )
        result = engine.search(req)
        top_indices = result.product_indices[:max_rank]

        # Check if expected terms appear in the product names of top results
        found_terms = set()
        for idx in top_indices:
            p = catalog.products[idx]
            name_lower = p.search_text.lower()
            for term in expected_terms:
                if term in name_lower:
                    found_terms.add(term)

        missing = [t for t in expected_terms if t not in found_terms]

        if not missing:
            PASS += 1
            status = "PASS"
        else:
            FAIL += 1
            status = "FAIL"

        top_names = [catalog.products[idx].name[:50] for idx in top_indices[:3]]
        print(f"  [{status}] q='{query}' ({result.total_count} results, {result.elapsed_ms:.1f}ms)")
        if missing:
            print(f"         missing terms: {missing}")
        print(f"         top: {top_names}")

    conn.close()

    print(f"\n{'='*40}")
    print(f"Results: {PASS} passed, {FAIL} failed, {PASS+FAIL} total")


if __name__ == "__main__":
    main()
