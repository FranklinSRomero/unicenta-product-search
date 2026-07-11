"""Verificación Fase 1 - conexión real a MariaDB."""
from consulta_productos.config import DatabaseConfig
from consulta_productos.database import DatabaseConnection
from consulta_productos.database.row_mapping import mysql_bit_to_bool, mysql_decimal

config = DatabaseConfig(
    host="localhost",
    port=3306,
    user="unicenta",
    password="local-development-password",
    database="unicentica",
)
conn = DatabaseConnection(config)

print("Test conexion...")
assert conn.test_connection(), "Connection failed"
print("Conexion exitosa")

rows = conn.execute("SELECT id, reference, code, name, pricesell, isservice, isscale, iscom FROM products LIMIT 3")
print(f"Productos: {len(rows)} filas")
for r in rows:
    print(f"  {r['code']} | {r['name']} | BIT: {mysql_bit_to_bool(r['isservice'])}")

rows = conn.execute(
    """
    SELECT p.id, p.reference, p.code, p.codetype, p.name,
           p.pricesell AS price_sell,
           p.category, c.name as cat_name, p.supplier, s.name as sup_name,
           p.uom, um.name as uom_name, p.isservice, p.isscale, p.iscom,
           p.texttip, p.memodate,
           COALESCE(SUM(sc.units), 0) as stock_total
    FROM products p
    LEFT JOIN categories c ON c.id = p.category
    LEFT JOIN suppliers s ON s.id = p.supplier
    LEFT JOIN uom um ON um.id = p.uom
    LEFT JOIN stockcurrent sc ON sc.product = p.id AND sc.location = %s
    GROUP BY p.id
    ORDER BY p.name
    LIMIT 5
""",
    ("0",),
)
print(f"Catalogo: {len(rows)} productos (con stock)")
for r in rows:
    price = mysql_decimal(r["price_sell"])
    print(f"  {r['code']:15s} {r['name']:35s} ${price:>10} stock={r['stock_total']:>8}")

total = conn.execute_one(
    """
    SELECT COUNT(*) as cnt FROM (
        SELECT p.id
        FROM products p
        LEFT JOIN categories c ON c.id = p.category
        LEFT JOIN suppliers s ON s.id = p.supplier
        LEFT JOIN uom um ON um.id = p.uom
        LEFT JOIN stockcurrent sc ON sc.product = p.id AND sc.location = '0'
        GROUP BY p.id
    ) as x
"""
)
assert total is not None
print(f"Total productos: {total['cnt']}")

conn.close()
print()
print("Fase 1 - Inicializacion COMPLETADA y VERIFICADA con DB real")
