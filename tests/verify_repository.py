"""Verificación del ProductRepository con DB real."""
from consulta_productos.config import DatabaseConfig
from consulta_productos.database import DatabaseConnection, ProductRepository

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

# Verify indexes
print(f"Token index size: {len(catalog.token_index)}")
print(f"Category index size: {len(catalog.category_index)}")
print(f"Supplier index size: {len(catalog.supplier_index)}")
print(f"Stock index: POSITIVO={len(catalog.stock_index.get('POSITIVO', ()))}")
print(f"Stock index: CERO={len(catalog.stock_index.get('CERO', ()))}")
print(f"Stock index: NEGATIVO={len(catalog.stock_index.get('NEGATIVO', ()))}")
print(f"Vocabulary size: {len(catalog.vocabulary)}")

# Verify negative stock
nag = catalog.stock_index.get("NEGATIVO", frozenset())
if nag:
    idx = next(iter(nag))
    p = catalog.get_product(idx)
    assert p is not None
    print(f"Sample negative stock: {p.code} | {p.name} | stock={p.stock_total}")

conn.close()
print()
print("ProductRepository verification: OK")
