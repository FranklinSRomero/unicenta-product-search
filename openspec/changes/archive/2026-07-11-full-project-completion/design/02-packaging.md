# Design: Packaging Pipeline

## Technical Approach

Two-stage Windows build: PyInstaller `onedir` → Inno Setup installer. Orchestrated by `packaging/build.sh` (MSYS2/bash on Windows, or WSL for version stamping). Version injected from `pyproject.toml`. Resources bundled on the `--add-data` path, not hardcoded.

## Architecture Decisions

### Decision: onedir NOT onefile

| Option | Tradeoff | Decision |
|--------|----------|----------|
| `--onefile` | Single .exe, but slow startup (extracts to temp), antivirus false positives | ❌ |
| `--onedir` | Folder with all DLLs, instant startup, easier DLL debugging | ✅ |

**Rationale**: Startup time matters for desktop app. `onedir` lets us inspect bundled DLLs and debug Win7 compat issues. Matches PyInstaller recommendation for Qt apps.

### Decision: Inno Setup over NSIS / WiX

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Inno Setup | Mature, single .iss file, Pascal scripting, wide Win7 support | ✅ |
| NSIS | More complex scripting, steeper learning curve | ❌ |
| WiX | XML-based, good for MSI, but heavy toolchain setup | ❌ |

**Rationale**: Inno Setup 6 works on Windows 7, produces a clean installer with Start Menu shortcuts, uninstaller, and version info with minimal config.

## Data Flow

```
packaging/build.sh (or build.bat)
  │
  ├── 1. version=$(python -c "from consulta_productos import __version__; print(__version__)")
  │       Reads pyproject.toml → version 0.1.0
  │
  ├── 2. pyinstaller packaging/consulta-productos.spec --noconfirm --clean
  │       Produces dist/consulta-productos/
  │       Contains: .exe, Qt DLLs, pymysql, rapidfuzz, resources/, python38.dll
  │
  ├── 3. powershell -c "Compress-Archive dist/consulta-productos dist/consulta-productos.zip"
  │       CI artifact upload uses the .zip (retention 7 days)
  │
  └── 4. iscc packaging/installer.iss
          Reads dist/consulta-productos/ → produces dist/ConsultaProductos-0.1.0-Setup.exe
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `packaging/consulta-productos.spec` | Create | PyInstaller spec: onedir, windowed, manifest for Win7, COLLECT with PyQt5 hooks |
| `packaging/installer.iss` | Create | Inno Setup script: OutputDir, AppName, StartMenu, Uninstall, version from #define |
| `packaging/build.sh` | Create | Orchestrator: clean → freeze → zip → installer. Exit code 0 on success. |
| `pyproject.toml` | Modify | Add `pyinstaller` to explicit dependency (was dev dep only). Add `pyinstaller-hooks-contrib` for PyQt5. |

## Interfaces / Contracts

```
packaging/consulta-productos.spec SPEC CONTRACT:
  - mode: onedir
  - console: False (windowed)
  - manifest: embedded XML with supportedOS Win7 GUID
  - VERSIONINFO: FileVersion=0.1.0, ProductVersion=0.1.0
  - datas: resources/ → resources/
  - hiddenimports: pymysql, rapidfuzz, PyQt5.sip

packaging/installer.iss SPEC CONTRACT:
  - AppName: ConsultaProductos
  - DefaultDirName: {pf}\ConsultaProductos
  - SetupIconFile: resources/icons/app.ico
  - Create: Start Menu shortcut, Desktop shortcut (optional)
  - Uninstall: full cleanup
```

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| Smoke | Build script runs without error | `bash packaging/build.sh --dry-run` (validate commands) |
| Smoke | `.spec` parses | `pyinstaller packaging/consulta-productos.spec --syntax-only` |
| Manual | onedir runs on Windows 10 | Copy dist/ to Win10 VM, launch .exe, verify UI renders |
| Manual | Installer runs on Win7 SP1 | Follow win7-build.md protocol (see 05-win7-compat) |
| CI | Build artifact `.zip` created | CI packaging job asserts `dist/*.zip` exists after build |
