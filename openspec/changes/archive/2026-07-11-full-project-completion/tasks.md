# Tasks: Full Project Completion

## Review Workload Forecast

| Field | Value |
|-------|-------|
| Estimated changed lines | 1200–1500 |
| 400-line budget risk | High |
| Chained PRs recommended | Yes |
| Suggested split | PR 1 (cross-cutting) → PR 2 (dialogs + CI) → PR 3 (packaging) → PR 4 (docs) → PR 5 (Win7) |
| Delivery strategy | auto-forecast (→ auto-chain) |
| Chain strategy | pending |

Decision needed before apply: No
Chained PRs recommended: Yes
Chain strategy: pending
400-line budget risk: High

### Suggested Work Units

| Unit | Goal | Likely PR | Focused test command | Runtime harness | Rollback boundary |
|------|------|-----------|----------------------|-----------------|-------------------|
| 1 | Cross-cutting test infra + CatalogSnapshot fix | PR 1 | `pytest -v tests/unit/test_session_manager.py -x` | `pytest -v --strict-markers -x` | Revert `tests/`, `pyproject.toml` |
| 2 | UI Dialogs + CI workflow | PR 2 | `pytest -v tests/unit/test_dialogs.py -x` | `python -m consulta_productos` (manual) | Revert `src/consulta_productos/ui/dialogs/`, `.github/` |
| 3 | Packaging pipeline (.spec, .iss, build.sh) | PR 3 | `pyinstaller packaging/consulta-productos.spec --syntax-only` | N/A — requires Windows build host | Revert `packaging/`, `pyproject.toml` |
| 4 | Developer docs (README, docs/, .env.example) | PR 4 | N/A — manual review | N/A — markdown files only | Revert `README.md`, `docs/`, `.env.example` |
| 5 | Win7 compat (manifest, build doc, test report) | PR 5 | N/A — manual verification | Win7 SP1 x64 VM test pass | Revert `packaging/`, `docs/` entries |

---

## Phase 1: Foundation — Cross-Cutting Test Infrastructure

- [x] **T1.1** `[test]` Fix `CatalogSnapshot` constructor in `tests/unit/test_session_manager.py` — replace manual construction with `CatalogBuilder(version=1).build()`; verify test passes
  - *spec_refs*: — | *design_ref*: `design/00-cross-cutting.md` | *depends_on*: — | *effort*: S | *priority*: P0 | *test_strategy*: unit | *parallel_group*: — | *domain*: cross-cutting

- [x] **T1.2** `[test]` Create `tests/conftest.py` with shared fixtures: `empty_catalog`, `sample_request`, `sample_result`, `engine_stub`, `temp_config`, `mock_db` (pytest fixtures)
  - *spec_refs*: — | *design_ref*: `design/00-cross-cutting.md` | *depends_on*: — | *effort*: S | *priority*: P0 | *test_strategy*: unit | *parallel_group*: P1-infra | *domain*: cross-cutting

- [x] **T1.3** `[test]` Create `tests/helpers.py` — `build_catalog(*products)` using `CatalogBuilder`, plus `assert_immutable`, `mock_db_factory`
  - *spec_refs*: — | *design_ref*: `design/00-cross-cutting.md` | *depends_on*: — | *effort*: S | *priority*: P0 | *test_strategy*: unit | *parallel_group*: P1-infra | *domain*: cross-cutting

- [x] **T1.4** `[test]` Create `tests/fixtures/mock_db.py` — `mock.patch` `DatabaseConnection` for CI when no real DB
  - *spec_refs*: — | *design_ref*: `design/00-cross-cutting.md` | *depends_on*: — | *effort*: S | *priority*: P1 | *test_strategy*: unit | *parallel_group*: P1-infra | *domain*: cross-cutting

- [x] **T1.5** `[config]` Add mypy overrides in `pyproject.toml` for `packaging`, `winreg`, `ctypes` imports; no `# type: ignore` on app code
  - *spec_refs*: — | *design_ref*: `design/00-cross-cutting.md` | *depends_on*: — | *effort*: S | *priority*: P1 | *test_strategy*: smoke | *parallel_group*: P1-infra | *domain*: cross-cutting

## Phase 2: Core — UI Dialogs

- [x] **T2.1** `[impl]` Create `_BaseDialog(QDialog)` in `src/consulta_productos/ui/dialogs/` with `center_on_parent()`, `_setup_standard_buttons()`, `_setup_layout()`
  - *spec_refs*: [NFR-UI-01, NFR-UI-02] | *design_ref*: `design/01-ui-dialogs.md` | *depends_on*: T1.2 | *effort*: S | *priority*: P0 | *test_strategy*: unit | *parallel_group*: P2-dialogs | *domain*: ui-dialogs

- [x] **T2.2** `[impl]` Create `ProductDetailDialog` — labeled fields + scroll area, renders `"—"` for null/empty fields
  - *spec_refs*: [FR-UI-01] | *design_ref*: `design/01-ui-dialogs.md` | *depends_on*: T2.1 | *effort*: M | *priority*: P0 | *test_strategy*: unit | *parallel_group*: P2-dialogs | *domain*: ui-dialogs

- [x] **T2.3** `[impl]` Create `AboutDialog` — app name, version, Python/PyQt5 versions, "Cerrar" button
  - *spec_refs*: [FR-UI-02] | *design_ref*: `design/01-ui-dialogs.md` | *depends_on*: T2.1 | *effort*: S | *priority*: P0 | *test_strategy*: unit | *parallel_group*: P2-dialogs | *domain*: ui-dialogs

- [x] **T2.4** `[impl]` Create `ConnectionDialog` — form (host, port, db, user, password, location_id), QThread-based `test_connection()`, signal `connection_accepted(DatabaseConfig)`
  - *spec_refs*: [FR-UI-03] | *design_ref*: `design/01-ui-dialogs.md` | *depends_on*: T2.1 | *effort*: M | *priority*: P0 | *test_strategy*: unit | *parallel_group*: P2-dialogs | *domain*: ui-dialogs

- [x] **T2.5** `[impl]` Update `dialogs/__init__.py` — export `ProductDetailDialog`, `AboutDialog`, `ConnectionDialog`, `SettingsDialog`
  - *spec_refs*: — | *design_ref*: `design/01-ui-dialogs.md` | *depends_on*: [T2.2, T2.3, T2.4] | *effort*: S | *priority*: P0 | *test_strategy*: smoke | *parallel_group*: — | *domain*: ui-dialogs

- [x] **T2.6** `[impl]` Modify `main_window.py` — add menu bar (Ayuda > Acerca de, Configuración > Conexión/Preferencias), wire `product_activated` → `ProductDetailDialog`
  - *spec_refs*: [FR-UI-01, FR-UI-02, FR-UI-03] | *design_ref*: `design/01-ui-dialogs.md` | *depends_on*: [T2.2, T2.3, T2.4] | *effort*: M | *priority*: P0 | *test_strategy*: integration | *parallel_group*: — | *domain*: ui-dialogs

- [x] **T2.7** `[test]` Write `tests/unit/test_dialogs.py` — unit tests for all dialogs: field rendering, null handling, keyboard nav (QTest.keyClick), ConnectionWorker mock success/failure, Settings tabs/columns
  - *spec_refs*: [FR-UI-01, FR-UI-02, FR-UI-03, NFR-UI-01, NFR-UI-02] | *design_ref*: `design/01-ui-dialogs.md` | *depends_on*: [T2.2, T2.3, T2.4, T1.2] | *effort*: M | *priority*: P0 | *test_strategy*: unit | *parallel_group*: — | *domain*: ui-dialogs

## Phase 3: Integration — CI Pipeline

- [x] **T3.1** `[config]` Create `.github/workflows/ci.yml` — 4 jobs: lint (`ruff check .`), typecheck (`mypy src/ tests/`), test (`pytest -m unit` on windows-latest, Python 3.8), packaging (main-only, pyinstaller + artifact upload); all use `uv sync --locked` + cache `~/.cache/uv`
  - *spec_refs*: [FR-CI-01, FR-CI-02, FR-CI-03, FR-CI-04, FR-CI-05, NFR-CI-01, NFR-CI-02] | *design_ref*: `design/04-ci-pipeline.md` | *depends_on*: [T1.2, T1.3, T1.4, T2.7] | *effort*: M | *priority*: P0 | *test_strategy*: smoke | *parallel_group*: — | *domain*: ci-pipeline

## Phase 4: Packaging Pipeline

- [x] **T4.1** `[config]` Create `packaging/consulta-productos.spec` — onedir, windowed, hiddenimports (pymysql, rapidfuzz, PyQt5.sip), datas (`resources/` → `resources/`), VERSIONINFO 0.1.0
  - *spec_refs*: [FR-PKG-01] | *design_ref*: `design/02-packaging.md` | *depends_on*: — | *effort*: M | *priority*: P1 | *test_strategy*: smoke | *parallel_group*: P4-packaging | *domain*: packaging

- [x] **T4.2** `[config]` Create `packaging/installer.iss` — Inno Setup: AppName=ConsultaProductos, DefaultDirName, Start Menu, uninstaller, version from `#define`
  - *spec_refs*: [FR-PKG-02] | *design_ref*: `design/02-packaging.md` | *depends_on*: T4.1 | *effort*: M | *priority*: P1 | *test_strategy*: manual | *parallel_group*: P4-packaging | *domain*: packaging

- [x] **T4.3** `[impl]` Create `packaging/build.sh` — phase: clean → freeze → zip → installer; exit 0 on success; log each step
  - *spec_refs*: [FR-PKG-03] | *design_ref*: `design/02-packaging.md` | *depends_on*: [T4.1, T4.2] | *effort*: S | *priority*: P1 | *test_strategy*: smoke | *parallel_group*: — | *domain*: packaging

- [x] **T4.4** `[config]` Add `pyinstaller`, `pyinstaller-hooks-contrib` to `pyproject.toml` explicit dependencies
  - *spec_refs*: — | *design_ref*: `design/02-packaging.md` | *depends_on*: — | *effort*: S | *priority*: P1 | *test_strategy*: smoke | *parallel_group*: P4-packaging | *domain*: packaging

- [x] **T4.5** `[test+impl]` Create `scripts/build_helpers.py` + tests for version extraction, dependency analysis, artifact naming, pyinstaller args, and pyproject.toml validation
  - *spec_refs*: [FR-PKG-01, FR-PKG-02] | *design_ref*: `design/02-packaging.md` | *depends_on*: — | *effort*: M | *priority*: P1 | *test_strategy*: unit | *parallel_group*: P4-packaging | *domain*: packaging

## Phase 5: Developer Documentation

- [x] **T5.1** `[doc]` Create `README.md` — prerequisites (Python 3.8, uv), setup (`uv sync`, `.env`), run (`uv run python -m consulta_productos`), test (`uv run pytest`), build links, "Last updated"
  - *spec_refs*: [FR-DOC-01] | *design_ref*: `design/03-dev-docs.md` | *depends_on*: [T2.6, T4.1] | *effort*: S | *priority*: P1 | *test_strategy*: manual | *parallel_group*: P5-docs | *domain*: dev-docs

- [x] **T5.2** `[doc]` Create `docs/architecture.md` — directory map, layer responsibilities (domain/database/search/ui), data flow ASCII, patterns (immutable models, repository, DI, pipeline)
  - *spec_refs*: [FR-DOC-02] | *design_ref*: `design/03-dev-docs.md` | *depends_on*: — | *effort*: M | *priority*: P1 | *test_strategy*: manual | *parallel_group*: P5-docs | *domain*: dev-docs

- [x] **T5.3** `[doc]` Create `docs/search-ranking.md` — `ranking_policy.json` weight reference, scoring formula, tuning examples, before/after
  - *spec_refs*: [FR-DOC-03] | *design_ref*: `design/03-dev-docs.md` | *depends_on*: — | *effort*: S | *priority*: P1 | *test_strategy*: manual | *parallel_group*: P5-docs | *domain*: dev-docs

- [x] **T5.4** `[doc]` Create `docs/database.md` — `CATALOG_QUERY` SQL, column descriptions, index recommendations, expected data volumes
  - *spec_refs*: [FR-DOC-04] | *design_ref*: `design/03-dev-docs.md` | *depends_on*: — | *effort*: S | *priority*: P1 | *test_strategy*: manual | *parallel_group*: P5-docs | *domain*: dev-docs

- [x] **T5.5** `[doc]` Create `.env.example` — documented variables: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `LOCATION_ID`
  - *spec_refs*: — | *design_ref*: `design/03-dev-docs.md` | *depends_on*: — | *effort*: S | *priority*: P1 | *test_strategy*: manual | *parallel_group*: P5-docs | *domain*: dev-docs

## Phase 6: Windows 7 Compatibility

- [x] **T6.1** `[config]` Embed Win7 `supportedOS` manifest + `uac_admin=False` in `packaging/consulta-productos.spec`
  - *spec_refs*: [FR-WIN-04] | *design_ref*: `design/05-win7-compat.md` | *depends_on*: T4.1 | *effort*: S | *priority*: P1 | *test_strategy*: manual | *parallel_group*: — | *domain*: win7-compat

- [x] **T6.2** `[doc]` Create `docs/windows7-build.md` — Python 3.8.10 download, VS C++ 2019, build steps, `dumpbin` DLL verification, VM test protocol
  - *spec_refs*: [FR-WIN-01, FR-WIN-02] | *design_ref*: `design/05-win7-compat.md` | *depends_on*: T6.1 | *effort*: M | *priority*: P2 | *test_strategy*: manual | *parallel_group*: — | *domain*: win7-compat

- [x] **T6.3** `[doc]` Create `docs/win7-test-report.md` — template for manual test pass results (app launch, connection, search, detail dialog, clean exit)
  - *spec_refs*: [FR-WIN-03] | *design_ref*: `design/05-win7-compat.md` | *depends_on*: T6.2 | *effort*: S | *priority*: P2 | *test_strategy*: manual | *parallel_group*: — | *domain*: win7-compat

## DAG Summary

```
T1.x (foundation)
  └── T2.x (dialogs)
       ├── T3.1 (CI)
       ├── T4.x (packaging) ─── T6.x (Win7)
       └── T5.x (docs)
```

Phases 4–6 are independent of Phase 3 (CI). Phases 5–6 depend on T4.1 (packaging .spec) for accurate docs/spec modification. Phase 5 docs (T5.2–T5.5) are independent of dialogs.
