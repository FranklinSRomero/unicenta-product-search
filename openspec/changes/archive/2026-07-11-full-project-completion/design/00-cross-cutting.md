# Design: Cross-Cutting Concerns

## Technical Approach

Logging, configuration, error handling, mypy compliance, and testing patterns shared across all 5 domains. Defined once, referenced from domain-specific designs.

## Architecture Decisions

### Decision: Shared testing fixtures & conftest

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Per-domain conftest.py | Independent, but duplicated setup | ❌ |
| Root tests/conftest.py | Single source of truth, all tests import | ✅ |
| Shared test helpers module | Centralized, importable by all test types | ✅ `tests/helpers.py` |

**Rationale**: Existing tests already import from `tests/fixtures/sample_products.py`. Adding `tests/conftest.py` for shared fixtures (sample_request, sample_result, engine_stub) plus a `tests/helpers.py` for builder utilities keeps DRY. The broken `CatalogSnapshot` fixture in `test_session_manager.py` is the immediate fix target.

### Decision: mypy strict strategy for new code

| Option | Tradeoff | Decision |
|--------|----------|----------|
| # type: ignore new files | Zero effort but type-unsafe | ❌ |
| Declare types at public API boundaries only | Pragmatic but misses interior errors | ❌ |
| Full strict typing on all new code | Best coverage, matches existing convention | ✅ |

**Rationale**: pyproject.toml already has `strict = true`. New dialogs, build scripts, docs, CI, and Win7 artifacts that contain Python code MUST satisfy `mypy src/ tests/` — no exceptions. Non-Python artifacts (YAML, .iss, .spec) validated by CI schema checks.

### Decision: Error propagation pattern

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Raise + catch at MainWindow | Simple but tight coupling | ❌ |
| Qt signal-based error propagation | Follows existing session_manager pattern | ✅ |
| Global error bus | Over-engineered for 3 dialogs | ❌ |

**Rationale**: Existing `SearchSessionManager` already uses `search_error` signals. UI dialogs emit `connection_failed`, `config_changed`, etc. signals that MainWindow connects to. No new exception hierarchy needed — reuse `database.errors.*`.

## Testing Infrastructure

| Change | File | Pattern |
|--------|------|---------|
| Fix CatalogSnapshot fixture | `tests/unit/test_session_manager.py` | Use `CatalogBuilder(version=1).build()` instead of manual construction |
| Shared test fixtures | `tests/conftest.py` | pytest fixtures: `empty_catalog()`, `sample_request()`, `sample_result()`, `engine_stub()` |
| Integration test helpers | `tests/helpers.py` | `build_catalog(*products)` using CatalogBuilder |
| CI mock DB | `tests/fixtures/mock_db.py` | pytest `mock.patch` for DatabaseConnection when CI has no DB |

## Config Reproducibility

All packages locked via `uv.lock`. Build script MUST run `uv sync --locked` before any step. No pip install outside uv.

## mypy Strict: Known Overrides

Existing third-party overrides in pyproject.toml (PyQt5, pymysql, rapidfuzz, dotenv, yaml) remain. New imports from `packaging`, `winreg`, `ctypes` (packaging/Win7) get overrides added. No `# type: ignore` on application code.
