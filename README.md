# ConsultaProductos

[English](README.md) | [Español](README.es.md)

Desktop application for product search and catalog browsing in MariaDB/MySQL. Built with **PyQt5 5.15.10** and **Python 3.8**.

Search tens of thousands of products with fuzzy matching, faceted filtering, spelling correction, abbreviation expansion, and synonym-aware ranking — all in a responsive desktop UI.

```text
┌─────────────────────────────────────────────────────────────┐
│  Consulta de Productos                              _ 🔍 X │
├──────────┬──────────────────────────────────────────────────┤
│ Facets   │  Search Bar                          [Sort ▼]   │
│          ├──────────────────────────────────────────────────┤
│ ☑ Cat A  │  Code    │ Name            │ Price   │ Stock   │
│ ☐ Cat B  │  PRD-001 │ Widget Alpha    │ $12.50  │    142  │
│ ☐ Cat C  │  PRD-002 │ Widget Beta     │  $8.75  │     23  │
│          │  ...     │ ...             │ ...     │    ...  │
│ Stock    │──────────────────────────────────────────────────│
│ ☑ In st. │                               142 results  0.3s │
│ ☐ Zero   │                                                │
└──────────┴──────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- **Python 3.8.x** (3.8.10 recommended — see [docs/windows7-build.md](docs/windows7-build.md) for Windows 7)
- **uv** ≥ 0.1.0 (fast Python package manager) — install from <https://github.com/astral-sh/uv>
- **MariaDB** or **MySQL** instance with a product catalog (the app is read-only)

### Setup

```bash
# 1. Clone and enter the project
git clone https://github.com/FranklinSRomero/unicenta-product-search.git
cd unicenta-product-search

# 2. Create virtualenv and install dependencies
uv sync --locked

# 3. Configure a database connection (optional if configured from the UI)
cp .env.example .env
# Edit .env with your MariaDB/MySQL credentials

# 4. (Optional) Verify the setup
uv run python -c "from consulta_productos import __version__; print(__version__)"
```

### Running

```bash
uv run python -m consulta_productos
```

The main window opens. The app loads the catalog from the database on startup (this may take a few seconds for large catalogs).

### Local MariaDB with Docker

Docker Compose provides an empty local MariaDB instance without requiring a `.env` file:

```bash
docker compose up -d
```

Its defaults are intentionally local-only. To change them, define `MYSQL_ROOT_PASSWORD`, `MYSQL_DATABASE`, `MYSQL_USER`, or `MYSQL_PASSWORD` in `.env`. To initialize it from a private catalog dump, set `DB_SEED_FILE` to that local file before the first startup. Database dumps are ignored by Git and must never be committed.

### Testing

```bash
# Run all unit tests
uv run pytest -v

# Run with type checking
uv run mypy src/

# Lint check
uv run ruff check .

# Full CI pipeline (lint → typecheck → test)
uv run ruff check . && uv run mypy src/ && uv run pytest -v --strict-markers -x
```

### Building a Standalone Executable

See [docs/windows7-build.md](docs/windows7-build.md) for the full build guide, including PyInstaller onedir creation and Inno Setup installer.

The generated Windows executable and installer are self-signed rather than signed by a publicly trusted certificate authority. Windows SmartScreen or antivirus software can therefore show a warning. Build artifacts are published only for personal use; verify their source and hash before running them.

Quick build (Linux/macOS validation only; real build requires Windows):

```bash
bash packaging/build.sh --dry-run
```

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                        UI Layer                               │
│  MainWindow ── SearchBar ── ResultTable ── FacetPanel        │
│       │                                                        │
│       ├── ProductDetailDialog  │  AboutDialog                 │
│       └── ConnectionDialog      │  SettingsDialog              │
├──────────────────────────────────────────────────────────────┤
│                    Session Layer                               │
│  SearchSessionManager ─── QThreadPool ─── Debounce 200ms      │
│       │                                                        │
│       └── SearchSession (history, filters, state)             │
├──────────────────────────────────────────────────────────────┤
│                    Search Pipeline                             │
│  SearchEngine ─── RankingPolicy ─── SynonymEngine             │
│       │            │                  │                        │
│       ├── SpellingAliasEngine  ├── AbbreviationExpander      │
│       ├── StopwordFilter       ├── UseCaseEngine             │
│       └── ProtectedPatternMatcher                             │
├──────────────────────────────────────────────────────────────┤
│                    Domain Layer                                │
│  Product ─── CatalogSnapshot ─── SearchRequest/Result         │
│       │                   │                                    │
│       └── FilterState ──── PriceRange ─── SortMode            │
├──────────────────────────────────────────────────────────────┤
│                    Database Layer                              │
│  DatabaseConnection ─── ProductRepository ─── Row Mapping     │
│       │                                                        │
│       └── MariaDB (read-only queries)                         │
└──────────────────────────────────────────────────────────────┘
```

See [docs/architecture.md](docs/architecture.md) for detailed layer descriptions and design decisions.

## Search & Ranking

The search engine runs a multi-step pipeline:

1. **Protect** identifiers (codes, references) from modification
2. **Normalize** text (lowercase, remove accents, strip special chars)
3. **Tokenize** the query
4. **Correct** spelling (approved aliases only)
5. **Expand** abbreviations
6. **Filter** stopwords
7. **Match** tokens (exact → prefix → synonym → use-case fallback)
8. **Score** results using `resources/ranking_policy.json` weights
9. **Apply** facet filters
10. **Sort** by relevance or selected sort mode

See [docs/search-ranking.md](docs/search-ranking.md) for weight reference, scoring formula, and tuning guide.

## Database

The app queries MariaDB/MySQL with a **read-only** user. The main SQL query joins `products`, `categories`, `suppliers`, `uom`, and `stockcurrent` tables.

See [docs/database.md](docs/database.md) for the full `CATALOG_QUERY`, column reference, index recommendations, and expected data volumes.

## Project Structure

```
product-search/
├── .github/workflows/ci.yml    # CI pipeline (ruff → mypy → pytest)
├── docs/                        # Design documentation
│   ├── architecture.md
│   ├── search-ranking.md
│   ├── database.md
│   └── windows7-build.md
├── packaging/                   # Build artifacts
│   ├── consulta-productos.spec  # PyInstaller spec
│   ├── installer.iss            # Inno Setup script
│   └── build.sh                 # Build orchestrator
├── resources/                   # Runtime resources (JSON configs, QSS)
│   ├── ranking_policy.json
│   ├── synonyms.json
│   ├── spelling_aliases.json
│   ├── abbreviations.json
│   ├── stopwords.json
│   ├── protected_patterns.json
│   ├── use_cases.json
│   └── styles.qss
├── scripts/                     # Build helper scripts
│   └── build_helpers.py
├── database/seed.sql             # Empty local Docker seed placeholder
├── docker-compose.yml            # Optional local MariaDB service
├── openspec/                     # Product specifications and archived changes
├── catalog_search_resources/     # Search vocabulary and evaluation resources
├── src/
│   └── consulta_productos/      # Main application package
│       ├── config/              # App config, paths, settings
│       ├── database/            # DB connection, repository, row mapping
│       ├── domain/              # Immutable domain models
│       ├── facets/              # (reserved for future)
│       ├── logging/             # Logging setup with rotation
│       ├── search/              # Search pipeline modules
│       ├── sessions/            # (reserved for future)
│       ├── ui/                  # PyQt5 widgets, dialogs, main window
│       └── workers/             # (reserved for future)
├── tests/
│   ├── conftest.py              # Shared fixtures
│   ├── helpers.py               # Test utilities (build_catalog, etc.)
│   ├── fixtures/                # Mock DB, sample products
│   ├── unit/                    # Unit tests
│   ├── integration/             # Integration tests
│   └── performance/             # Performance tests
├── .env.example                 # Environment config template
├── pyproject.toml               # Project metadata, deps, tool config
└── uv.lock                      # Locked dependency versions
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_HOST` | `localhost` | MariaDB host |
| `DB_PORT` | `3306` | MariaDB port |
| `DB_NAME` | — | Database name |
| `DB_USER` | — | Database user |
| `DB_PASSWORD` | — | Database password |
| `LOCATION_ID` | `0` | Stock location/warehouse ID |

Persistent settings (columns, window geometry, preferences) are saved to `%APPDATA%/ConsultaProductos/config.json` (Windows) or `~/.config/ConsultaProductos/config.json` (Linux).

## Tech Stack

| Component | Version | Purpose |
|-----------|---------|---------|
| Python | 3.8.x | Runtime |
| PyQt5 | 5.15.10 | Desktop UI framework |
| PyMySQL | 1.1.0 | MariaDB/MySQL connector |
| rapidfuzz | 3.9.1 | Fuzzy string matching |
| python-dotenv | 1.0.1 | .env file loader |
| pytest | 7.4.4 | Test framework |
| mypy | 1.8.0 | Static type checking (strict mode) |
| ruff | 0.1.14 | Python linter |
| PyInstaller | 6.3.0 | Application freezing |
| Inno Setup | 6.x | Windows installer |

## License

Personal project — not licensed for redistribution.

---

*Last updated: 2026-07-11 · Version 0.1.0*
