# Architecture — ConsultaProductos

## Overview

ConsultaProductos follows a **layered architecture with domain-centric design**. Each layer has a single responsibility and communicates with adjacent layers through well-defined interfaces. Domain models are **immutable dataclasses** — the core of the system has no mutable state.

```
User Input
    │
    ▼
┌─────────────────┐   Signals / Slots   ┌──────────────────────┐
│   UI Layer      │◄──────────────────►│  Session Layer        │
│  (PyQt5 Widgets)│                     │  (QThread + Debounce) │
└────────┬────────┘                     └──────────┬───────────┘
         │                                         │
         │  Domain Models                           │  SearchRequest
         ▼                                         ▼
┌──────────────────────────────────────────────────────────────┐
│                    Search Pipeline                            │
│  SearchEngine — Tokenize → Match → Score → Filter → Sort    │
└──────────┬───────────────────────────────────────────┬───────┘
           │                                           │
           ▼                                           ▼
┌──────────────────┐                     ┌──────────────────────┐
│  Domain Layer    │                     │  Database Layer      │
│  Immutable       │◄──────────────────►│  ProductRepository   │
│  Models          │   Product tuple     │  → MariaDB           │
└──────────────────┘                     └──────────────────────┘
```

## Layer Responsibilities

### 1. Domain Layer — `src/consulta_productos/domain/`

Pure Python dataclasses with **zero dependencies** on PyQt5, database, or search infrastructure. All models are `frozen=True` — once constructed, they cannot be modified.

| File | Key Types | Responsibility |
|------|-----------|----------------|
| `product.py` | `Product` | Immutable product model with computed properties (`stock_state`, `product_type_label`) |
| `catalog.py` | `CatalogSnapshot`, `CatalogBuilder` | Immutable catalog with pre-built search indices (token, category, supplier, stock, price); `CatalogBuilder` constructs one via `add_product()` / `build()` |
| `search_query.py` | `SearchRequest`, `SearchResult`, `FilterState`, `Facet`, `FacetValue`, `Suggestion`, `SortMode`, `StockState`, `PriceRange` | Complete request/response model family for search operations |

**Key patterns:**
- **Builder pattern**: `CatalogBuilder` constructs the complex `CatalogSnapshot` with its many indices
- **Immutable snapshots**: `CatalogSnapshot` is loaded once at startup and never mutated — avoids threading issues
- **Value objects**: `FilterState`, `PriceRange`, `SortMode` are immutable and compared by value

### 2. Database Layer — `src/consulta_productos/database/`

MariaDB/MySQL access layer. Read-only by design — no INSERT/UPDATE/DELETE operations.

| File | Key Types | Responsibility |
|------|-----------|----------------|
| `connection.py` | `DatabaseConnection`, `DatabaseError`, `ConnectionError`, `QueryError` | Single-connection manager with `connect()`, `execute()`, `execute_one()`, `test_connection()` |
| `product_repository.py` | `ProductRepository`, `CATALOG_QUERY`, `row_to_product()` | Loads products from DB, builds search text, converts rows to `Product` via `row_to_product()` |
| `row_mapping.py` | `mysql_bit_to_bool()`, `mysql_decimal()`, `mysql_str()`, `mysql_datetime()`, `mysql_int()` | Robust type conversion functions handling PyMySQL's varied return types |

**Key patterns:**
- **Repository pattern**: `ProductRepository` abstracts the DB query behind `load_all()` / `build_catalog()`
- **Safe row mapping**: `row_mapping.py` handles every PyMySQL edge case (`bytes`, `bytearray`, `None`, `int`, `Decimal`, `str`)
- **Context manager**: `DatabaseConnection.cursor()` uses `@contextmanager` for reliable cleanup

### 3. Search Pipeline — `src/consulta_productos/search/`

The search pipeline processes raw user text through a chain of transformations, then matches against the catalog index.

| File | Key Types | Stage | Responsibility |
|------|-----------|-------|----------------|
| `normalization.py` | `normalize()`, `normalize_identifier()` | Pre-processing | Lowercase, strip accents, remove non-alphanumeric chars |
| `tokenization.py` | `tokenize()`, `tokenize_query()`, `build_prefixes()`, `extract_important_tokens()` | Pre-processing | Split text into tokens, filter short/trivial tokens |
| `protector.py` | `ProtectedPatternMatcher`, `PatternDef` | Stage 1 | Detect codes, EANs, and references — protect from spelling/abbrev changes |
| `spelling.py` | `SpellingAliasEngine` | Stage 2 | Apply approved spelling corrections to unprotected tokens |
| `abbrev.py` | `AbbreviationExpander` | Stage 3 | Expand known abbreviations (e.g., "ml" → "mililitro") |
| `stopwords.py` | `StopwordFilter` | Stage 3b | Remove noise words; preserve critical ones in identifier searches |
| `synonyms.py` | `SynonymEngine` | Post-match | Expand matched terms to business synonyms (bidirectional) |
| `use_cases.py` | `UseCaseEngine`, `UseCase` | Fallback | Intent-based expansion when literal matches are insufficient |
| `ranking.py` | `RankingPolicy` | Scoring | Weight definitions loaded from `resources/ranking_policy.json` |
| `engine.py` | `SearchEngine` | Orchestrator | Full pipeline: protect → normalize → tokenize → correct → expand → match → score → filter → sort |
| `session.py` | `SearchSession` | State | Per-session state: current request, result history (max 50), filters, sort mode |
| `session_manager.py` | `SearchSessionManager`, `SearchTask`, `SearchTaskSignals` | Threading | QThreadPool-based async search with per-session 200ms debounce |

**Pipeline flow** (from `SearchEngine.search()` in `engine.py`):

```python
# Pseudocode of the pipeline (engine.py lines 79-164)
raw_tokens = tokenize_query(query)                   # Normalize + split
protected = protector.protect_tokens(raw_tokens)     # Lock identifiers
corrected = spelling.correct_all(raw_tokens, protected)  # Fix typos
expanded = abbrev.expand_all(corrected, protected)   # Expand abbreviations
filtered = stopwords.filter_tokens(expanded)          # Remove noise
important = extract_important_tokens(filtered)        # Drop short tokens
matched = match_tokens(important)                     # Literal match
if not matched:                                       # Fallback
    use_case_tokens = use_cases.expand(query)
    matched = match_tokens(use_case_tokens, require_all=False)
scored = score_products(matched, important)           # Apply weights
filtered = apply_filters(scored, filters)             # Facet filtering
sorted = sort_results(filtered, sort_mode)           # Sort
```

**Key patterns:**
- **Pipeline pattern**: Each search module is a self-contained, independently testable filter/transformer
- **Dependency Injection**: `SearchEngine` receives all engines in `__init__` — easy to mock in tests
- **Strategy pattern**: `RankingPolicy` is pluggable; weights live in a JSON file, not hardcoded

### 4. Session Layer — `src/consulta_productos/search/session_manager.py`

Manages concurrent search sessions with thread safety and responsive UI.

- `SearchSessionManager` (QObject) manages up to 20 `SearchSession` instances
- Each session has its own `QTimer` implementing **200ms debounce** — fast typers don't trigger N searches
- `SearchTask` (QRunnable) executes the actual search in `QThreadPool` (max 2 workers)
- Results delivered via `result_ready(session_id, SearchResult)` signal
- Oldest session auto-evicted when limit reached

```python
# Session lifecycle (session_manager.py)
session_mgr = SearchSessionManager(engine=engine)
sid = session_mgr.create_session()       # → "s0001"
session_mgr.search(sid, "widget", filters)  # Debounce 200ms
# ... timer fires → _flush_pending → QThreadPool.start(task)
# ... task runs → signals finished
session_mgr.close_session(sid)
```

### 5. UI Layer — `src/consulta_productos/ui/`

PyQt5 widgets with clean separation between presentation and logic.

| File | Key Types | Responsibility |
|------|-----------|----------------|
| `main_window.py` | `MainWindow` | Window chrome, menu (Configuración → Conexión/Preferencias, Ayuda → Acerca de), status bar |
| `widgets/search_bar.py` | `SearchBar` | Text input with `search_requested(str)` signal |
| `widgets/result_view.py` | `ResultTableView` | Product list with `product_activated(Product)` signal on double-click |
| `widgets/facet_panel.py` | `FacetPanel` | Filter sidebar with `filter_changed(FilterState)` signal |
| `widgets/product_model.py` | — | Qt table model for product data |
| `dialogs/__init__.py` | Exports | `ProductDetailDialog`, `AboutDialog`, `ConnectionDialog`, `SettingsDialog` |
| `dialogs/base_dialog.py` | `_BaseDialog(QDialog)` | Shared dialog scaffold: `center_on_parent()`, standard buttons, layout setup |
| `dialogs/product_detail.py` | `ProductDetailDialog` | Read-only product detail with scroll area, "—" for null fields |
| `dialogs/about_dialog.py` | `AboutDialog` | Version info (app name, version, Python/PyQt5) |
| `dialogs/connection_dialog.py` | `ConnectionDialog` | DB config form with `QThread`-based `test_connection()`, emits `connection_accepted(DatabaseConfig)` |
| `dialogs/settings_dialog.py` | `SettingsDialog` | Preferences: visible columns, max results, debounce, workers |

**Key patterns:**
- **Signal/Slot**: All inter-widget communication via Qt signals — no direct coupling
- **Passive View**: Widgets emit signals, `MainWindow` orchestrates the flow
- **QSS Theming**: `resources/styles.qss` loaded at startup via `ConsultaProductosApp._load_stylesheet()`
- **Screens**: Standard keyboard navigation (Tab, Enter, Escape) per NFR-UI-02

### 6. Application Bootstrap — `src/consulta_productos/application.py`

`ConsultaProductosApp` (in `application.py`) wires everything together:

1. Sets high-DPI attributes (`AA_EnableHighDpiScaling`, `AA_UseHighDpiPixmaps`)
2. Creates `QApplication` with app name/version
3. Ensures data directories exist (`ensure_dirs()`)
4. Loads persisted settings
5. Configures rotating file logging (`logging/setup.py`)
6. Loads QSS stylesheet
7. Creates `DatabaseConnection` from config
8. Creates `MainWindow` with the connection
9. Shows window, enters Qt event loop

```python
# Entry point (__main__.py)
from consulta_productos.application import main
if __name__ == "__main__":
    main()
```

## Data Flow — Complete Session

```text
User types "widget" in SearchBar
    │
    ▼
SearchBar.search_requested.emit("widget")
    │
    ▼
MainWindow._on_search("widget")
    │
    ▼
SearchSessionManager.search(sid, "widget", filters)
    │  ┌─ Reset 200ms debounce timer
    ▼
[Debounce timer fires after 200ms of no typing]
    │
    ▼
SearchTask.run() — in QThreadPool worker thread
    │  └─ SearchEngine.search(request)
    │       ├─ tokenize_query → protect → correct → expand → filter
    │       ├─ match_tokens (exact → prefix → synonym → use-case)
    │       ├─ score_products (apply RankingPolicy weights)
    │       ├─ apply_filters (category, supplier, stock, price, uom, type)
    │       ├─ sort_results (relevance or selected SortMode)
    │       └─ build_facets (counts from result set)
    │
    ▼
SearchTaskSignals.finished.emit(session_id, SearchResult)
    │
    ▼
MainWindow._on_result_ready(session_id, result)
    │  ├─ _result_view.set_products(products)
    │  ├─ _facet_panel.update_facets(facets)
    │  └─ Status bar updated
```

## Configuration & Persistence

| Data | Location | Format | Managed By |
|------|----------|--------|------------|
| DB credentials | `.env` or `config.json` | Key-value / JSON | `python-dotenv` / `AppConfig` |
| Window geometry | `QSettings` (registry) | Qt binary | `MainWindow._restore_geometry()` |
| User preferences | `config.json` | JSON | `AppConfig.save()` / `AppConfig.load()` |
| Search logs | `%LOCALAPPDATA%/ConsultaProductos/logs/` | Rotating text | `logging/setup.py` |
| Runtime resources | `resources/*.json` | JSON | `config/paths.py` → `get_resource_path()` |

## Patterns & Principles

| Pattern | Where | Why |
|---------|-------|-----|
| **Immutable models** | `domain/` | Thread-safe, no defensive copies, easy to cache and compare |
| **Repository** | `database/ProductRepository` | Abstracts SQL behind `load_all()` / `build_catalog()` |
| **Dependency Injection** | `SearchEngine.__init__` | All engines injectable — trivial to mock in tests |
| **Pipeline** | `search/` modules | Each transform is independent, testable, composable |
| **Builder** | `domain/catalog.CatalogBuilder` | Constructs complex `CatalogSnapshot` with many interrelated indices |
| **Strategy** | `RankingPolicy` | Ranking weights are data-driven (JSON file), not code |
| **Observer** | Qt Signals/Slots | `SearchSessionManager.result_ready` → `MainWindow._on_result_ready` |
| **Template Method** | `_BaseDialog` | Shared `center_on_parent()`, `_setup_standard_buttons()`, `_setup_layout()` |

## Thread Safety

- **Domain models** are immutable — safe to pass between threads
- **CatalogSnapshot** is loaded once, shared read-only across threads
- **SearchTask** (QRunnable) does all work in `QThreadPool` threads; results are emitted as Qt signals (automatically marshalled to main thread)
- **SearchSessionManager** is a `QObject` — all public methods called from main thread
- **Configuration** is read at startup; changes require restart

## Directory Map

```
src/consulta_productos/
├── __init__.py
├── __main__.py                    # Entry point: python -m consulta_productos
├── application.py                 # ConsultaProductosApp bootstrap
├── config/
│   ├── __init__.py
│   ├── paths.py                   # Resource path resolution (dev + PyInstaller)
│   └── settings.py                # AppConfig, DatabaseConfig, global `settings`
├── database/
│   ├── __init__.py
│   ├── connection.py              # DatabaseConnection, error types
│   ├── product_repository.py      # ProductRepository, CATALOG_QUERY
│   └── row_mapping.py             # Type-safe MySQL→Python converters
├── domain/
│   ├── __init__.py
│   ├── catalog.py                 # CatalogSnapshot (immutable), CatalogBuilder
│   ├── product.py                 # Product (immutable)
│   └── search_query.py           # SearchRequest/Result, filters, enums
├── facets/                        # (reserved)
├── logging/
│   ├── __init__.py
│   └── setup.py                   # Rotating file + console logging
├── search/
│   ├── __init__.py
│   ├── abbrev.py                  # AbbreviationExpander
│   ├── engine.py                  # SearchEngine (pipeline orchestrator)
│   ├── normalization.py           # Text normalization
│   ├── protector.py               # ProtectedPatternMatcher
│   ├── ranking.py                 # RankingPolicy (weight definitions)
│   ├── session.py                 # SearchSession (state + history)
│   ├── session_manager.py         # SearchSessionManager (threading + debounce)
│   ├── spelling.py                # SpellingAliasEngine
│   ├── stopwords.py               # StopwordFilter
│   ├── synonyms.py                # SynonymEngine
│   ├── tokenization.py            # Tokenization + prefix building
│   └── use_cases.py               # UseCaseEngine (intent expansion)
├── sessions/                      # (reserved)
├── ui/
│   ├── __init__.py
│   ├── main_window.py             # MainWindow (QMainWindow)
│   ├── dialogs/
│   │   ├── __init__.py
│   │   ├── about_dialog.py        # AboutDialog
│   │   ├── base_dialog.py         # _BaseDialog (shared scaffold)
│   │   ├── connection_dialog.py   # ConnectionDialog
│   │   ├── product_detail.py      # ProductDetailDialog
│   │   └── settings_dialog.py     # SettingsDialog
│   └── widgets/
│       ├── __init__.py
│       ├── facet_panel.py         # FacetPanel
│       ├── product_model.py       # Qt table model
│       ├── result_view.py         # ResultTableView
│       └── search_bar.py          # SearchBar
└── workers/                       # (reserved)
```

---

*Last updated: 2026-07-11 · Version 0.1.0*
