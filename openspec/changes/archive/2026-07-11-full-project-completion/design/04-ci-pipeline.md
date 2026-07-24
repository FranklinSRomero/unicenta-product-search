# Design: CI Pipeline

## Technical Approach

Single `.github/workflows/ci.yml` with 4 jobs: lint, typecheck, test, packaging. Windows `windows-latest` runner with Python 3.8. `uv` for dependency management. Cached `~/.cache/uv` between runs. Packaging job runs only on push to main.

## Architecture Decisions

### Decision: GitHub Actions over self-hosted / Azure

| Option | Tradeoff | Decision |
|--------|----------|----------|
| GitHub Actions | Free for public repos, Windows runner available, tight GitHub integration | ✅ |
| Self-hosted Jenkins | Full control but maintenance burden | ❌ |
| Azure Pipelines | More Windows images but separate accounts | ❌ |

**Rationale**: GitHub Actions provides `windows-latest` with Python 3.8 available, native `actions/upload-artifact`, and zero-infrastructure setup. No additional CI config needed.

### Decision: uv sync --locked, not pip

| Option | Tradeoff | Decision |
|--------|----------|----------|
| `uv sync --locked` | Deterministic, respects uv.lock, faster than pip | ✅ |
| `pip install -e .` | Works but ignores uv.lock, non-reproducible | ❌ |
| `pip install -r requirements.txt` | Extra file to maintain | ❌ |

**Rationale**: Project already uses uv and has `uv.lock`. `uv sync --locked` ensures CI uses the exact same dependency tree as development. Caching `~/.cache/uv` avoids re-downloading wheels.

### Decision: Job matrix, single Python version

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Single 3.8 | Matches `requires-python = "==3.8.*"` | ✅ |
| Matrix 3.8 + 3.9 | Extra coverage but project is 3.8-locked | ❌ |

**Rationale**: `pyproject.toml` enforces `requires-python = "==3.8.*"`. Testing on other versions would use different stdlib/syntax and is not representative.

## Data Flow

```
[push to main / PR targeting main]
        │
        ├── ruff (lint) ──────── fail fast if any warning
        ├── mypy (typecheck) ─── fail on any type error
        ├── pytest (test) ────── fail on any test failure
        │    └── artifacts: coverage.xml, test-reports.xml
        │
        └── packaging (main only)
             └── pyinstaller .spec → .zip → upload artifact
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `.github/workflows/ci.yml` | Create | 4-job workflow with matrix, uv caching, artifact upload |
| `.github/workflows/ci.yml` | Modify | (future) Add release job when tags are created |

## Threat Matrix

| Boundary | Applicability | Design Response | Planned RED Tests |
|----------|---------------|-----------------|-------------------|
| Documentation-like paths | N/A — no script-as-doc patterns | — | — |
| Git repository selection | N/A — CI handles checkout via `actions/checkout` | — | — |
| Commit state | N/A — CI runs after commit, no commit-state logic | — | — |
| Push state | N/A — CI pushes only via bot PR merge, no custom push logic | — | — |
| PR commands | N/A — GH Actions triggers on PR events; only `pull_request_target` would need threat modeling | — | — |

## Interfaces / Contracts

```yaml
# .github/workflows/ci.yml contract
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps: [checkout → uv sync --locked → ruff check .]

  typecheck:
    runs-on: ubuntu-latest
    steps: [checkout → uv sync --locked → mypy src/ tests/]

  test:
    runs-on: windows-latest
    steps: [checkout → uv sync --locked → pytest -m unit ...]

  packaging:
    runs-on: windows-latest
    if: github.event_name == 'push'
    steps: [checkout → uv sync --locked → pyinstaller .spec → upload dist/]
```

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| CI | Workflow validates | Create a PR branch, verify all 3 required jobs (lint, typecheck, test) execute and pass |
| CI | Artifact upload (main only) | Push to main, verify packaging job runs and .zip appears in workflow run |
| CI | uv cache hit | Run workflow twice, verify second run uses cached dependencies |
