# Proposal: full-project-completion

## Intent

Complete the product-search PyQt5 desktop app to "proyecto terminado" per the 46-phase master plan (Phases 10–14 + gaps). Core search pipeline is solid; remaining work covers broken tests, missing UI dialogs, packaging, docs, and Win7 verification.

## Scope

### In Scope
- Fix `test_session_manager.py` — CatalogSnapshot constructor mismatch
- UI dialogs: product detail, DB config, about box
- Integration tests for DB + search pipeline
- PyInstaller .spec + Inno Setup installer
- README, dev setup guide, .env.example
- GitHub Actions CI (lint → type-check → test)
- Win7 SP1 compatibility verification

### Non-Goals (explicitly deferred)
- New search features or engines
- Database write / admin operations
- Web or mobile frontends
- i18n / multi-language
- Performance tuning of existing pipeline

## Assumptions

- Master plan phase list is authoritative for scope
- Existing code passes mypy strict (fixes are additive)
- PyInstaller onedir is sufficient (no single-file .exe)
- Win7 verification = manual test pass, not CI automation
- DB credentials configurable via .env + dialog

## Capabilities

> openspec/specs/ is empty — all capabilities below are NEW.

### New Capabilities
- `ui-dialogs`: Product detail, connection config, about dialogs
- `packaging`: PyInstaller build + Inno Setup installer
- `dev-docs`: README, setup guide, .env.example
- `ci-pipeline`: GitHub Actions for lint, type-check, test
- `win7-compat`: Windows 7 SP1 verification artifacts

### Modified Capabilities
- None

## Approach

5 chained PRs in dependency order, each ≤400 lines:

1. **PR #1** (critical path): Fix `test_session_manager.py` + integration test infra
2. **PR #2**: UI dialogs + CI workflow
3. **PR #3**: Packaging pipeline (PyInstaller → Inno Setup)
4. **PR #4**: Docs + dev setup
5. **PR #5**: Win7 verification

Strict TDD: write/update test first, implement, verify with `pytest && mypy src/ tests/ && ruff check .`.

## First-Slice Boundary

PR #1 is the first deliverable slice: fix the broken test constructor and ship integration test infrastructure. Everything else chains from this.

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `tests/unit/test_session_manager.py` | Modified | Fix CatalogSnapshot constructor args |
| `tests/integration/` | New | DB + search integration tests |
| `src/consulta_productos/ui/dialogs/` | New 3 files | ProductDetail, ConfigDialog, About |
| `packaging/` | New 2+ files | .spec, .iss script |
| `docs/` | New 2+ files | README, setup guide |
| `.github/workflows/ci.yml` | New | CI workflow |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Win7 Python 3.8 compat | High | Test with oldest 3.8 build; embed compat manifest |
| PyInstaller Qt plugin bundling | Medium | Test onedir early; document DLL deps |
| Scope creep | Medium | Strict PR boundaries; defer non-essentials |

## Rollback Plan

Per-PR revert (`git revert <sha>`). PR #1 is critical path — no subsequent PR works without it. If packaging fails, app runs from source (not a rollback blocker).

## Dependencies

- PyInstaller 6.3.0 (already a dev dep)
- Inno Setup 6 (Windows build host)
- Windows 7 SP1 VM (verification)

## Success Criteria

- [ ] `pytest -v --strict-markers -x` — all pass
- [ ] `mypy src/ tests/` — 0 errors
- [ ] `ruff check .` — 0 errors
- [ ] UI dialogs render and function correctly
- [ ] `pyinstaller` produces runnable onedir build
- [ ] Inno Setup compiles `installer.exe`
- [ ] README covers setup, config, and build steps
- [ ] CI passes on push to main
- [ ] Win7 SP1: app launches, DB connect, search works
