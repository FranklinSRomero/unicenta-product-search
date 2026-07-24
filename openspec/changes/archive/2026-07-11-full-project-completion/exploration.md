## Exploration: full-project-completion

### Current State

The project at `/home/steven/dev/frank/product-search/consulta-productos/` is a PyQt5 desktop application for product search against a MariaDB (Unicenta POS) backend. It implements a layered architecture with domain-driven design, an in-memory search index, and a full search pipeline.

**Stack verified**: Python 3.8, PyQt5 5.15.10, PyMySQL 1.1.0, rapidfuzz 3.9.1, pytest 7.4.4, mypy 1.8.0 (strict), ruff 0.1.14, PyInstaller 6.3.0 (dev dep), uv package manager.

**3 commits** on main, all changes from sdd-init through present.

### Implemented Architecture

```
src/consulta_productos/
├── __init__.py, __main__.py, application.py  # Entry points
├── domain/              # ✅ Complete — Product, CatalogSnapshot, SearchQuery models
│   ├── product.py       # @dataclass(frozen) Product with stock_state, product_type_label
│   ├── catalog.py       # CatalogSnapshot (immutable), CatalogBuilder with full index
│   └── search_query.py  # FilterState, SearchRequest, SearchResult, Facet, SortMode, PriceRange
├── database/            # ✅ Complete — MariaDB read-only layer
│   ├── connection.py    # DatabaseConnection (pymysql wrapper, single conn)
│   ├── errors.py        # Typed exceptions
│   ├── product_repository.py  # ProductRepository with full CATALOG_QUERY
│   └── row_mapping.py   # mysql_bit_to_bool, mysql_decimal, mysql_str, mysql_datetime, mysql_int
├── search/              # ✅ Complete — Full search pipeline
│   ├── engine.py        # SearchEngine with pipeline: normalize→protect→spelling→abbrev→stop→match→score→filter→sort
│   ├── normalization.py # normalize() — NFKD, lowercase, accent-strip, special-char removal
│   ├── tokenization.py  # tokenize, tokenize_query, build_prefixes, extract_important_tokens
│   ├── synonyms.py      # SynonymEngine — bidirectional synonym expansion from JSON
│   ├── spelling.py      # SpellingAliasEngine — approved high-confidence corrections
│   ├── abbrev.py        # AbbreviationExpander — global abbreviation expansion
│   ├── protector.py     # ProtectedPatternMatcher — EAN, refs, measurements
│   ├── stopwords.py     # StopwordFilter — stopwords, low-weight, never-drop sets
│   ├── use_cases.py     # UseCaseEngine — intent-based fallback expansion
│   ├── ranking.py       # RankingPolicy — weight-driven scoring from JSON policy
│   ├── session.py       # SearchSession model with history
│   └── session_manager.py  # SearchSessionManager — QThreadPool, per-session debounce, signals
├── ui/                  # ✅ Mostly complete — Python-based widgets (no Qt Designer)
│   ├── main_window.py   # MainWindow with QSplitter (facets|results), status bar, keyboard shortcuts
│   └── widgets/
│       ├── search_bar.py     # QLineEdit + clear button + debounce timer
│       ├── facet_panel.py    # QScrollArea with QGroupBox checkboxes per facet
│       ├── result_view.py    # QTableView with custom delegate (stock coloring)
│       └── product_model.py  # QAbstractTableModel for Product list
│   └── dialogs/         # ⚠️ Empty __init__.py only
├── config/              # ✅ Complete
│   ├── settings.py      # AppConfig global singleton with JSON persistence
│   └── paths.py         # Resource path resolution (dev + PyInstaller _MEIPASS)
├── logging/             # ✅ Complete
│   └── setup.py         # RotatingFileHandler (10MB, 5 files) + console (WARNING)
├── facets/              # ⚠️ EMPTY DIRECTORY (Python package with no files)
├── sessions/            # ⚠️ EMPTY DIRECTORY (Python package with no files)
└── workers/             # ⚠️ EMPTY DIRECTORY (Python package with no files)
```

**Resources** (15 files):
- `synonyms.json` — 41 curated synonym groups across 8 domains (papeleria, oficina, manualidades, etc.)
- `spelling_aliases.json` — 149 approved high-confidence spelling corrections
- `abbreviations.json` — 18 global + 7 context-sensitive abbreviation definitions
- `protected_patterns.json` — 5 patterns (EAN, alphanumeric refs, decimal measurement, pack qty, ref marker)
- `stopwords.json` — 18 search stopwords, 11 low-weight terms, "ref" in never_drop
- `use_cases.json` — 21 intent-based expansion cases
- `ranking_policy.json` — 15 weight values + 3 penalties
- `styles.qss` — 380-line comprehensive Material-inspired stylesheet
- 4 SVG icons (app, check, close-tab, down-arrow)
- `brands.json`, `colors.json`, `presentations.json`, `product_families.json`, `vocabulary_candidates.json`, `search_resources_bundle.json`

**Tests** (5 unit test files + 4 verify scripts):
- `test_domain.py` — Product, CatalogSnapshot, FilterState, SearchRequest, SearchResult
- `test_search.py` — normalization, tokenization, synonyms
- `test_search_engine.py` — full engine with matching, sorting, filtering, facets, performance
- `test_session_manager.py` — SearchSession + SearchSessionManager with qtbot
- `test_row_mapping.py` — BIT, Decimal, str, datetime, int conversions
- `test_catalog.py` — Performance benchmarks for catalog build + search
- 4 `verify_*.py` scripts for real DB validation
- Test fixtures: `sample_products.py` (7 rows), `search_test_cases.json` (167 cases)

### Gaps vs Master Plan (Phases 0-14)

| Phase | Area | Status | Details |
|-------|------|--------|---------|
| 0 | Project scaffold | ✅ DONE | pyproject.toml, uv.lock, .python-version, .gitignore |
| 1 | Domain models | ✅ DONE | Product, CatalogSnapshot, CatalogBuilder, SearchQuery models |
| 2 | DB layer | ✅ DONE | DatabaseConnection, ProductRepository, row_mapping, CATALOG_QUERY |
| 3 | Search normalization | ✅ DONE | normalize(), tokenize(), normalize_identifier() |
| 4 | Search pipeline | ✅ DONE | engine.py with full pipeline, all engines implemented |
| 5 | Synonyms | ✅ DONE | SynonymEngine with bidirectional expansion |
| 6 | Spelling aliases | ✅ DONE | SpellingAliasEngine with 149 corrections |
| 7 | Abbreviations | ✅ DONE | AbbreviationExpander with global + context-sensitive |
| 8 | Use cases | ✅ DONE | UseCaseEngine with 21 intent expansions |
| 9 | Ranking + protected patterns | ✅ DONE | RankingPolicy + ProtectedPatternMatcher |
| 10 | UI | ⚠️ PARTIAL | MainWindow + widgets done. Product detail dialog MISSING. Suggestions MISSING. Connection config dialog MISSING. |
| 11 | Sessions + threading | ✅ DONE | SearchSession + SearchSessionManager with QThreadPool, debounce |
| 12 | Facets | ⚠️ PARTIAL | Facet models in domain + FacetPanel in UI are DONE. But `facets/` package directory is EMPTY — no standalone facet logic. |
| 13 | Workers | ❌ MISSING | `workers/` package directory is EMPTY. No QThread worker subclasses, no load/cache workers. |
| 14 | Packaging & distribution | ❌ MISSING | `packaging/` directory EMPTY. No PyInstaller spec, no Inno Setup script, no NSIS script, no .exe build config. |

**Additional gaps identified:**
- `sessions/` package directory is EMPTY — the session logic lives in `search/session.py` and `search/session_manager.py`
- `ui/dialogs/` — only `__init__.py` exists, no actual dialogs (product detail, config, about)
- `docs/` — completely empty directory
- `README.md` — completely empty file
- **No integration tests** — `tests/integration/` has only `__init__.py`
- **No Windows 7 SP1 compatibility verification** (target platform requirement)
- **No Inno Setup/NSIS installer script**
- **No PyInstaller `.spec` file** (PyInstaller listed as dev dep but unused)
- **Broken test**: `test_session_manager.py` instantiates `CatalogSnapshot` with wrong parameters (uses `version="test-v1"`, `categories=[]`, `suppliers=[]`, `tokens_by_id={}`, `ids_by_token={}` which don't match the real constructor)
- **No `.env.example`** or documented DB credentials for dev setup
- **No CI/GitHub Actions configuration**

### Technical Constraints Assessment

| Constraint | Status | Notes |
|------------|--------|-------|
| Python 3.8 | ✅ | `.python-version: 3.8`, `requires-python = "==3.8.*"` |
| PyQt5 5.15.10 | ✅ | Locked in pyproject.toml and uv.lock |
| mypy strict | ✅ | `strict = true` with third-party overrides for PyQt5/PyMySQL/rapidfuzz |
| pytest | ✅ | pytest 7.4.4 with pytest-qt, pytest-cov, markers (unit/integration/performance) |
| ruff | ✅ | ruff 0.1.14, py38 target, comprehensive rule set |
| uv | ✅ | uv.lock present, deps managed by uv |
| PyInstaller onedir | ⚠️ | Listed as dev dep but no .spec file, no build config |
| Inno Setup | ❌ | No .iss script anywhere |
| MariaDB read-only | ✅ | Connection uses read-only pattern, no write operations |
| Windows 7 SP1 x64 | ❌ | No verification, PyQt5 5.15.10 requires Win7+ but untested |

### Architecture Alignment

The existing code is **well-aligned** with the intended layered architecture:
- `domain/` — Immutable value objects and domain models (Builder pattern for CatalogSnapshot)
- `database/` — Repository pattern (ProductRepository), clean interface
- `search/` — Pipeline pattern (SearchEngine chains engines), DI for testability
- `sessions/` — SearchSession + SearchSessionManager (in search/, not standalone sessions/)
- `workers/` — Empty, but search uses QThreadPool + QRunnable instead of QThread workers
- `ui/` — PyQt5 widgets, separated from logic (MainWindow orchestrates, widgets are dumb)
- `facets/` — Empty, but facet logic lives in search/engine.py _build_facets() + domain/search_query.py

**Misalignment**: The empty `facets/`, `sessions/`, and `workers/` packages suggest the initial plan envisioned separate packages for these, but the implementation consolidated logic into `search/` and `ui/`. This is fine architecturally — the layers are intact.

### Existing Tests, Configs, and Packaging

**Tests**: 5 unit test files, 1 performance test, 4 DB verification scripts, 2 fixture files
- Coverage targets: `src/consulta_productos` (from pyproject.toml)
- Test markers: unit, integration, performance
- Integration tests: directory exists but EMPTY

**Configs**: pyproject.toml (comprehensive), openspec/config.yaml, .python-version, .gitignore, uv.lock, docker-compose.yml

**Packaging**: NONE. PyInstaller is a dev dependency but no build artifacts exist.

### Risks and Blockers

1. **ORDER**: Scope risk — 46 phases is massive. The SDD must carefully chunk this into reviewable work units. Recommend targeting the phases that have the highest impact-to-effort ratio first.

2. **BROKEN TEST**: `test_session_manager.py` creates a `CatalogSnapshot` with fields that don't exist in the real class (`categories`, `suppliers`, `tokens_by_id`, `ids_by_token`, `version` as string). This test would fail at runtime. Needs fixing before any further work.

3. **WINDOWS 7 SP1**: PyQt5 5.15.10 theoretically supports Windows 7 SP1, but PyMySQL and rapidfuzz dependencies need verification. The application must be compiled with a Python 3.8 build that targets Windows 7 (official Python 3.8.10+ dropped Win7 support in later patches — may need 3.8.9 or embedding manifest).

4. **PACKAGING GAP**: No PyInstaller spec means no deliverable. The entire packaging pipeline (build → installer → update) must be built from scratch. This is likely the most time-consuming phase.

5. **DATABASE CONFIG**: DB credentials were hardcoded in verification scripts. Users deploying to real environments needed an environment- or UI-based configuration mechanism.

6. **INTEGRATION TEST GAP**: No integration tests exist. The verify scripts test against the real DB but are not part of the pytest suite. CI cannot validate against real data.

7. **EMPTY DOCS**: README is empty, docs/ is empty. No onboarding or setup instructions for new developers.

### Ready for Proposal

Yes — the exploration is complete. The core search pipeline (Phases 0-11) is solid. The gaps are clearly identified and can be addressed by the master plan's Phases 10-14 plus packaging, docs, and devops.

**Recommendation to orchestrator**: Proceed with sdd-propose. The proposal should prioritize:
1. Fixing the broken `test_session_manager.py` test
2. Adding missing UI dialogs (product detail, config)
3. Building the packaging pipeline (PyInstaller → Inno Setup)
4. Creating essential docs (README, setup guide)
5. Windows 7 SP1 compatibility verification
