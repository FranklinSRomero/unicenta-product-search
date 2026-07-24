# ci-pipeline Specification

## Purpose

GitHub Actions CI workflow: lint, type-check, test across Python versions, cache management, and packaging artifact upload.

## Requirements

### FR-CI-01: Workflow trigger and matrix

The system SHALL provide `.github/workflows/ci.yml` triggered on push to main and pull requests targeting main, testing across Python 3.8 matrix.

#### Scenario: CI runs on PR

- GIVEN a pull request is opened against `main`
- WHEN the CI workflow triggers
- THEN jobs SHALL execute: ruff → mypy → pytest (3.8)
- AND the workflow SHALL fail if any job fails

#### Scenario: CI runs on push to main

- GIVEN a push to `main`
- WHEN the workflow triggers
- THEN all jobs SHALL execute including packaging artifact build

### FR-CI-02: Lint job

The lint job SHALL run `ruff check .` with the project's ruff configuration.

#### Scenario: Lint passes

- GIVEN the CI environment
- WHEN `ruff check .` is executed
- THEN SHALL exit 0 with zero warnings
- AND the job SHALL be marked green

### FR-CI-03: Type-check job

The type-check job SHALL run `mypy src/ tests/` with strict mode.

#### Scenario: mypy passes

- GIVEN the CI environment with all dependencies installed via `uv sync`
- WHEN `mypy src/ tests/` is executed
- THEN SHALL exit 0 with zero type errors
- AND the job SHALL be marked green

### FR-CI-04: Test job

The test job SHALL run `pytest -v --strict-markers -x --tb=short --cov=consulta_productos --cov-report=xml` with the unit marker only (no real DB).

#### Scenario: All tests pass

- GIVEN the CI environment with `uv sync`
- WHEN `pytest` is executed with above flags
- THEN all unit tests SHALL pass
- AND coverage XML SHALL be generated

### FR-CI-05: Packaging artifact

On push to main, the CI SHALL build a PyInstaller onedir and upload it as a workflow artifact.

#### Scenario: Artifact uploaded

- GIVEN the CI is running on push to main
- WHEN the packaging job completes
- THEN a `.zip` of the onedir SHALL be uploaded with retention-days=7

### NFR-CI-01: uv sync lock

All jobs SHALL run `uv sync --locked` to ensure deterministic dependency resolution from uv.lock.

### NFR-CI-02: Cache strategy

The `uv` cache directory (`~/.cache/uv`) SHALL be cached between runs. pip cache SHALL NOT be used; all dependency resolution goes through uv.
