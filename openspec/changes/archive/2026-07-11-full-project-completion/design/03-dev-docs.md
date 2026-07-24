# Design: Developer Documentation

## Technical Approach

Five Markdown documents written at project root (`README.md`) and in `docs/`. Each targets a specific audience (new dev, search tuner, DBA, Win7 builder). All include "Last updated" date and reference `pyproject.toml` version. Cross-referenced to code symbols using relative paths.

## Architecture Decisions

### Decision: README as entry point, docs/ for depth

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Single README with everything | Easy to find, but too long | ❌ |
| README + docs/ with focused files | README is short onboarding; each doc is self-contained | ✅ |

**Rationale**: README covers "clone → setup → run → test" in under 100 lines. Each `docs/*.md` dives deep into one concern. No mkdocs/Sphinx — plain Markdown committed to repo.

### Decision: No automated doc generation

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Sphinx/MkDocs from docstrings | Fancy but heavy, Python 3.8 compat issues | ❌ |
| Hand-written Markdown | Simple, no build step, code reference by path | ✅ |

**Rationale**: The codebase is 15 Python modules — not enough for a doc framework. Hand-written docs with explicit `src/consulta_productos/*.py` references are sufficient and zero-maintenance for the build pipeline.

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `README.md` | Create | Project purpose, prerequisites (Python 3.8, uv), setup (`uv sync`, `.env`), run (`uv run python -m consulta_productos`), test (`uv run pytest`), build steps link |
| `docs/architecture.md` | Create | Layered+domain architecture: directory map, layer responsibilities, data flow ASCII, key patterns (immutable models, repository, DI, pipeline) |
| `docs/search-ranking.md` | Create | `ranking_policy.json` weight reference, scoring formula (`score = Σ(weight × match) — penalties`), tuning examples, before/after |
| `docs/database.md` | Create | `CATALOG_QUERY` SQL (from `product_repository.py`), column descriptions, index recommendations, expected data volumes |
| `docs/windows7-build.md` | Create | Python 3.8.10 download, VS C++ 2019, build steps, DLL verification with `dumpbin`/Dependency Walker, VM test protocol (see design 05) |
| `.env.example` | Create | `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `LOCATION_ID` — all blank, documented |

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| Manual | README setup steps | Follow from scratch on clean machine — time from git clone to `uv run python -m consulta_productos` |
| Manual | architecture.md accuracy | Verify directory tree matches actual `src/consulta_productos/` |
| Manual | search-ranking.md tuning | Adjust a weight in `ranking_policy.json`, re-run search, verify results match documented expectation |
| Manual | database.md query | Run `CATALOG_QUERY` against real MariaDB, verify column count and names match doc |
| Manual | windows7-build.md | Full Win7 VM test pass (see 05-win7-compat design) |
