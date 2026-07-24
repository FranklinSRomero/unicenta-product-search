# dev-docs Specification

## Purpose

Developer onboarding and architecture documentation: README, setup guide, architectural decisions, database schema, and Windows 7 build instructions.

## Requirements

### FR-DOC-01: README.md

The project root SHALL contain a README.md covering purpose, prerequisites, setup, and build steps.

#### Scenario: Developer reads README and can set up

- GIVEN a developer with Python 3.8 and uv installed
- WHEN they follow README.md from "Prerequisites" through "Running"
- THEN they SHALL be able to start the application from source with `uv run python -m consulta_productos`
- AND the instructions SHALL include `uv sync`, `.env` configuration, and `uv run pytest` steps

### FR-DOC-02: docs/architecture.md

The docs/ directory SHALL contain architecture.md describing the layered+domain architecture.

#### Scenario: New developer understands the codebase layout

- GIVEN the developer opens docs/architecture.md
- THEN it SHALL contain: directory map, layer descriptions (domain/database/search/ui), data flow diagram ASCII, and key patterns (immutable models, repository, DI, pipeline)

### FR-DOC-03: docs/search-ranking.md

The docs/ directory SHALL contain search-ranking.md documenting ranking weights, penalty rules, and tuning guidance.

#### Scenario: Tuning ranking weights

- GIVEN the developer reads docs/search-ranking.md
- THEN they SHALL understand each weight in ranking_policy.json, the scoring formula, and how to adjust weights
- AND SHALL find examples of before/after tuning

### FR-DOC-04: docs/database.md

The docs/ directory SHALL contain database.md describing the queried MariaDB views and schema assumptions.

#### Scenario: Understanding DB schema

- GIVEN the developer reads docs/database.md
- THEN they SHALL find the CATALOG_QUERY SQL, column descriptions, index requirements, and expected data volumes

### FR-DOC-05: docs/windows7-build.md

The docs/ directory SHALL contain windows7-build.md with step-by-step build and test instructions for Windows 7 SP1.

#### Scenario: Building on Win7

- GIVEN a Windows 7 SP1 VM with Python 3.8.10 and VS C++ 2019 installed
- WHEN the developer follows windows7-build.md steps
- THEN they SHALL produce a working onedir build and run the app
- AND SHALL have instructions for DLL dependency verification

### NFR-DOC-01: Documentation freshness

All docs SHALL include a "Last updated" date and reference the pyproject.toml version.
