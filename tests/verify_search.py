"""Verificación del buscador con DB real."""
from consulta_productos.config import DatabaseConfig
from consulta_productos.database import DatabaseConnection, ProductRepository
from consulta_productos.domain.search_query import FilterState, SearchRequest
from consulta_productos.search import (
    AbbreviationExpander,
    ProtectedPatternMatcher,
    RankingPolicy,
    SearchEngine,
    SpellingAliasEngine,
    StopwordFilter,
    SynonymEngine,
    UseCaseEngine,
)

config = DatabaseConfig(
    host="localhost",
    port=3306,
    user="unicenta",
    password="local-development-password",
    database="unicentica",
)
conn = DatabaseConnection(config)
repo = ProductRepository(conn, location_id="0")

catalog = repo.build_catalog(version=1)
print(f"Catalog version: {catalog.version}")
print(f"Products: {catalog.count}")
print(f"Loaded at: {catalog.loaded_at}")

p = catalog.get_product(0)
assert p is not None
print(f"First product: {p.code} | {p.name} | stock={p.stock_total}")

# SearchEngine con todos los módulos del pipeline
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

for query in ["esfero", "cuaderno", "cinta", "boligrafo", "tijeras", "ARCHIVADOR", "adehesivas", "para escribir"]:
    req = SearchRequest(
        session_id="verify",
        request_version=1,
        catalog_version=1,
        query=query,
        filters=FilterState(),
    )
    result = engine.search(req)
    print(f"\n  Query: '{query}' => {result.total_count} resultados ({result.elapsed_ms:.1f}ms)")
    if result.product_indices:
        first = catalog.products[result.product_indices[0]]
        print(f"  Top: {first.code} | {first.name} | {first.stock_total}")
        for f in result.facets[:2]:
            vals = ", ".join(f"{v.label}({v.count})" for v in f.values[:3])
            print(f"  Facet {f.label}: {vals}...")

# Búsqueda sin resultados
req = SearchRequest(
    session_id="verify",
    request_version=1,
    catalog_version=1,
    query="xyzzy_unknown",
    filters=FilterState(),
)
result = engine.search(req)
assert result.total_count == 0, f"Expected 0, got {result.total_count}"
print("\n  Unknown query: OK (0 results)")

conn.close()
print()
print("Search verification: OK")
