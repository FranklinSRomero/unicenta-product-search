# Database — ConsultaProductos

## Overview

ConsultaProductos connects to a **MariaDB** (or MySQL) instance and executes **read-only queries** against the product catalog. The application never writes to the database — it uses a single `SELECT` query to load the catalog at startup.

## Connection

Connection is configured via environment variables (`.env`) or the Connection dialog in the UI.

| Parameter | Env Variable | Default | App Config |
|-----------|-------------|---------|------------|
| Host | `DB_HOST` | `localhost` | `DatabaseConfig.host` |
| Port | `DB_PORT` | `3306` | `DatabaseConfig.port` |
| Database | `DB_NAME` | — | `DatabaseConfig.database` |
| User | `DB_USER` | — | `DatabaseConfig.user` |
| Password | `DB_PASSWORD` | — | `DatabaseConfig.password` |
| Location ID | `LOCATION_ID` | `0` | `DatabaseConfig.location_id` |

The location ID selects which warehouse/stock location's inventory to query. In a single-warehouse setup, use `"0"`.

### Read-Only User

It is **strongly recommended** to configure a read-only database user:

```sql
CREATE USER 'consulta_reader'@'%' IDENTIFIED BY 'strong_password';
GRANT SELECT ON my_catalog.* TO 'consulta_reader'@'%';
FLUSH PRIVILEGES;
```

The application issues no INSERT, UPDATE, DELETE, DDL, or stored procedure calls. A `GRANT SELECT` user is the minimum and safest privilege level.

## Main Query: CATALOG_QUERY

The entire product catalog is loaded by a single query defined in [`ProductRepository`](../src/consulta_productos/database/product_repository.py) (lines 22–49):

```sql
SELECT
    p.id,
    p.reference,
    p.code,
    p.codetype,
    p.name,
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
```

The `%s` parameter is the **location ID** — it filters stock quantities to a specific warehouse.

## Column Reference

| Column | Source Table | Type | Description |
|--------|-------------|------|-------------|
| `id` | `products` | VARCHAR / INT | Primary key |
| `reference` | `products` | VARCHAR | Supplier reference / SKU |
| `code` | `products` | VARCHAR | Internal product code |
| `codetype` | `products` | VARCHAR | Code classification (nullable) |
| `name` | `products` | VARCHAR | Product display name |
| `price_sell` | `products.pricesell` | DECIMAL | Selling price |
| `category_id` | `products.category` | VARCHAR / INT | FK to categories |
| `category_name` | `categories.name` | VARCHAR | Category display name |
| `supplier_id` | `products.supplier` | VARCHAR / INT | FK to suppliers (nullable) |
| `supplier_name` | `suppliers.name` | VARCHAR | Supplier display name |
| `uom_id` | `products.uom` | VARCHAR / INT | FK to uom (nullable) |
| `uom_name` | `uom.name` | VARCHAR | Unit of measure name |
| `isservice` | `products.isservice` | BIT / TINYINT | Is a service product |
| `isscale` | `products.isscale` | BIT / TINYINT | Is sold by weight |
| `iscom` | `products.iscom` | BIT / TINYINT | Is a composite/kit product |
| `texttip` | `products.texttip` | TEXT | Product description / notes |
| `memodate` | `products.memodate` | DATETIME | Memo/last-updated date (nullable) |
| `stock_total` | `COALESCE(SUM(sc.units), 0)` | DECIMAL | Computed: sum of stock units at location |

## Stock Logic

Stock is computed per-location by joining `stockcurrent` with a location filter:

```sql
LEFT JOIN stockcurrent sc ON sc.product = p.id AND sc.location = %s
```

If `sc.units` is NULL (no stock record for that location), `COALESCE` returns 0.

The application classifies stock into three states via `Product.stock_state` ([product.py](../src/consulta_productos/domain/product.py) lines 36–43):

| State | Condition | Description |
|-------|-----------|-------------|
| `POSITIVO` | `stock_total > 0` | In stock |
| `CERO` | `stock_total == 0` | Out of stock |
| `NEGATIVO` | `stock_total < 0` | Negative stock (over-sold or receiving discrepancy) |

These states are used as facet filters in the UI (FacetPanel → Stock).

## Index Recommendations

For good query performance with catalogs of 50k–200k products, the following indexes are recommended:

```sql
-- Primary key (usually already indexed)
ALTER TABLE products ADD PRIMARY KEY (id);

-- Lookup indexes for JOINs
ALTER TABLE products ADD INDEX idx_category (category);
ALTER TABLE products ADD INDEX idx_supplier (supplier);
ALTER TABLE products ADD INDEX idx_uom (uom);

-- Text search columns (used in _build_search_text)
ALTER TABLE products ADD INDEX idx_code (code);
ALTER TABLE products ADD INDEX idx_reference (reference);
ALTER TABLE products ADD INDEX idx_name (name);

-- Stock lookup
ALTER TABLE stockcurrent ADD INDEX idx_product_location (product, location);
```

**Without** these indexes, the `LEFT JOIN` on large tables may cause full table scans. The query already uses `ORDER BY p.name` — an index on `products.name` helps the sort.

## Expected Data Volumes

| Table | Estimated Rows | Growth |
|-------|---------------|--------|
| `products` | 20,000–200,000 | Linear with catalog size |
| `categories` | 50–2,000 | Rarely changes |
| `suppliers` | 100–5,000 | Slow growth |
| `uom` | 10–100 | Static |
| `stockcurrent` | Same as products | Updated daily |

The query loads the **entire product catalog** into memory at startup. For 100k products, this is approximately:

- ~50 MB for `Product` objects (Python)
- ~30 MB for `CatalogSnapshot` indices (token, category, supplier, stock, price)
- ~200 MB peak during construction (`CatalogBuilder`)

Total: **~300 MB RAM** for a 100k-product catalog. This is a one-time load; incremental or lazy loading is not implemented.

## Schema Assumptions

The query assumes the following tables exist:

| Table | Role |
|-------|------|
| `products` | Main product catalog |
| `categories` | Product categories (lookup) |
| `suppliers` | Supplier list (lookup) |
| `uom` | Units of measure (lookup) |
| `stockcurrent` | Current stock by product + location |

All joins are `LEFT JOIN` — missing lookup records produce empty strings (not NULL products).

## Row Mapping

Because PyMySQL returns MariaDB data types in varied Python formats (e.g., `BIT(1)` can be `int`, `bool`, `bytes`, or `bytearray`), the application uses safe conversion functions in [`row_mapping.py`](../src/consulta_productos/database/row_mapping.py):

| Function | Handles | Returns |
|----------|---------|---------|
| `mysql_str(value)` | `None`, `bytes`, `bytearray`, `str` | `str` |
| `mysql_decimal(value)` | `None`, `int`, `float`, `Decimal`, `str`, `bytes` | `Decimal` |
| `mysql_bit_to_bool(value)` | `None`, `bool`, `int`, `bytes`, `bytearray`, `str` | `bool` |
| `mysql_datetime(value)` | `None`, `datetime`, `str` | `Optional[datetime]` |
| `mysql_int(value)` | `None`, `int`, `bytes`, `str` | `int` |

The `row_to_product()` function in [`product_repository.py`](../src/consulta_productos/database/product_repository.py) (lines 80–109) uses these mappers to construct a `Product` dataclass from each database row.

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| "Can't connect to MySQL server" | Wrong host/port or MariaDB not running | Verify `DB_HOST`/`DB_PORT`, check `systemctl status mariadb` |
| "Access denied for user" | Wrong credentials or no remote access | Verify `DB_USER`/`DB_PASSWORD`, check `user@host` grants |
| "Unknown database" | `DB_NAME` doesn't exist | `CREATE DATABASE` or correct the name |
| App starts but shows 0 products | Empty table or wrong location ID | Check `SELECT COUNT(*) FROM products` and try `LOCATION_ID=0` |
| Memory high at startup | Large catalog loaded entirely in RAM | Expected for 100k+ products (~300 MB peak) |

## Related Files

| File | Purpose |
|------|---------|
| [`src/consulta_productos/database/connection.py`](../src/consulta_productos/database/connection.py) | `DatabaseConnection` — connect, execute, test |
| [`src/consulta_productos/database/product_repository.py`](../src/consulta_productos/database/product_repository.py) | `ProductRepository` — catalog loading |
| [`src/consulta_productos/database/row_mapping.py`](../src/consulta_productos/database/row_mapping.py) | Type-safe MySQL→Python conversion |
| [`src/consulta_productos/config/settings.py`](../src/consulta_productos/config/settings.py) | `DatabaseConfig` — connection parameters |
| [`.env.example`](../.env.example) | Environment variable template |

---

*Last updated: 2026-07-11 · Version 0.1.0*
