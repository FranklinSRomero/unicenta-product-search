# Windows 7 SP1 Build — ConsultaProductos

## Overview

This guide covers building and running ConsultaProductos on **Windows 7 SP1 (x64)**. Python 3.8.10 is the last CPython release that officially supports Windows 7 — later 3.8.x builds require `api-ms-win-core-path-l1-1-0.dll` (KB4474419).

**Two approaches:**

1. **Build on Windows 7** — Install Python + VS C++ redist + PyInstaller directly on the Win7 VM
2. **Build on modern Windows, deploy to Win7** — Build on Windows 10/11, copy the onedir to Win7

Both produce a standalone `consulta-productos.exe` that runs on a clean Win7 SP1 system.

## Prerequisites

### Windows 7 SP1 Updates

Ensure the VM has **all critical updates** installed via Windows Update, including:

- **KB4474419** (SHA-2 code signing support) — required for Python 3.8.x installer
- **KB4490628** (SHA-2 update for Windows 7 SP1)
- Service Pack 1 (already installed on SP1)

Verify via `winver` — it should report "Windows 7 SP1" and "Build 7601".

### Approach 1: Native Build on Win7

#### 1. Install Python 3.8.10

1. Download from python.org:
   - **URL**: <https://www.python.org/ftp/python/3.8.10/python-3.8.10-amd64.exe>
   - SHA256: `584b1caea311f5c0228436a02050d06af1a1fb1ce6d3d2def1ecc18ccb83d18c`
   - File: `python-3.8.10-amd64.exe` (64-bit)
2. **During installation, UNCHECK** "Install launcher for all users" — the py launcher does not work on Win7
3. **CHECK** "Add Python to PATH"
4. Click "Install" and wait for completion
5. Verify: `python --version` → `Python 3.8.10`

#### 2. Install Visual C++ 2019 Redistributable

PyQt5 requires the VC++ 2019 runtime.

1. Download: <https://aka.ms/vs/16/release/vc_redist.x64.exe>
2. Run the installer (no special options needed)
3. Verify: `vcruntime140.dll` should exist in `C:\Windows\System32\`

Alternatively, the DLLs can be bundled in the PyInstaller onedir (PyInstaller includes them automatically).

#### 3. Install uv (Package Manager)

```batch
:: Download and install uv
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

:: Or download uv-x86_64-pc-windows-msvc.zip from GitHub releases
:: https://github.com/astral-sh/uv/releases
```

#### 4. Clone and Build

```batch
git clone <repo-url>
cd consulta-productos

:: Install dependencies
uv sync --locked

:: Build with PyInstaller
bash packaging\build.sh
:: or directly:
uv run pyinstaller packaging\consulta-productos.spec
```

> **Note**: On Win7, `bash` requires Git Bash or WSL. If not available, run `pyinstaller` directly.

#### 5. Verify the Build

```batch
:: Check the onedir exists
dir dist\consulta-productos\

:: Check DLL dependencies
dumpbin /dependents dist\consulta-productos\consulta-productos.exe
```

### Approach 2: Cross-Build (Modern Windows → Win7)

Build on Windows 10/11, copy the onedir to Win7.

**Build command (Windows 10/11):**

```batch
uv sync --locked
uv run pyinstaller packaging\consulta-productos.spec
```

**Deploy to Win7:**

1. Copy the entire `dist\consulta-productos\` directory to the Win7 VM
2. On Win7, run `consulta-productos\consulta-productos.exe` directly
3. No installation needed (onedir is self-contained)

## DLL Dependency Verification

After building, verify all required DLLs are present:

```batch
dumpbin /dependents dist\consulta-productos\consulta-productos.exe
```

Expected DLLs:

| DLL | Source | Location |
|-----|--------|----------|
| `python38.dll` | Python 3.8.10 install | In onedir (PyInstaller) |
| `vcruntime140.dll` | VS C++ 2019 Redist | In onedir or System32 |
| `vcruntime140_1.dll` | VS C++ 2019 Redist | In onedir or System32 |
| `msvcp140.dll` | VS C++ 2019 Redist | In onedir or System32 |
| `Qt5Core.dll` | PyQt5 5.15.10 | In onedir (PyInstaller hook) |
| `Qt5Gui.dll` | PyQt5 5.15.10 | In onedir |
| `Qt5Widgets.dll` | PyQt5 5.15.10 | In onedir |
| `Qt5Svg.dll` | PyQt5 5.15.10 | In onedir (if SVG icons used) |
| `api-ms-win-core-path-l1-1-0.dll` | KB4474419 | System32 (may be missing — see below) |

### Missing DLL: api-ms-win-core-path-l1-1-0.dll

If `dumpbin` shows `api-ms-win-core-path-l1-1-0.dll` as missing:

1. Install **KB4474419** from Microsoft Update Catalog
2. Reboot the VM
3. Re-check: the DLL should now be in `C:\Windows\System32\`

If Python 3.8.10 was installed before this KB, Python may still fail to start. Reinstall Python 3.8.10 after the KB is applied.

## PyInstaller Manifest

The `.spec` file at [`packaging/consulta-productos.spec`](../packaging/consulta-productos.spec) includes an embedded application manifest with:

- **Windows 7 supportedOS GUID**: `{35138b9a-5d96-4fbd-8e2d-a2440225f93a}`
- **UAC elevation**: `asInvoker` (no admin prompt — the app is read-only and needs no elevation)

```xml
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">
    <application>
      <supportedOS Id="{35138b9a-5d96-4fbd-8e2d-a2440225f93a}"/>
    </application>
  </compatibility>
  <trustInfo xmlns="urn:schemas-microsoft-com:trustInfo.v1">
    <security>
      <requestedPrivileges>
        <requestedExecutionLevel level="asInvoker" uiAccess="false"/>
      </requestedPrivileges>
    </security>
  </trustInfo>
</assembly>
```

## Inno Setup Installer

To create a Windows installer:

1. Install [Inno Setup 6](https://jrsoftware.org/isdl.php) (or later)
2. Open `packaging/installer.iss` in Inno Setup Compiler
3. Compile: `iscc packaging\installer.iss` → produces `dist\ConsultaProductos-Setup-0.1.1.exe`

The installer installs to `%ProgramFiles%\ConsultaProductos`, creates Start Menu and Desktop shortcuts, and includes an uninstaller.

## VM Test Protocol

### Test Environment

- **OS**: Windows 7 SP1 x64 (clean install)
- **Python**: 3.8.10 (no py launcher)
- **VS C++**: 2019 Redistributable
- **KB4474419**: SHA-2 update installed
- **No IDE, no dev tools, no debugging packages** — pure end-user environment

### Test Pass Checklist

| # | Test | Expected Result | Pass/Fail |
|---|------|----------------|-----------|
| 1 | Launch app from Start Menu | Window appears within 10 seconds | ☐ |
| 2 | Connection dialog opens | Ayuda → Acerca de → dialog with version info | ☐ |
| 3 | Configure DB connection | Configuración → Conexión, enter valid credentials, click Probar | ☐ |
| 4 | Catalog loads | Status shows "N productos" after initialization | ☐ |
| 5 | Basic search | Type product name → results appear in table | ☐ |
| 6 | Facet filtering | Click category facet → results narrow | ☐ |
| 7 | Product detail | Double-click a product → detail dialog with all fields | ☐ |
| 8 | Sort results | Click column header or change sort mode | ☐ |
| 9 | Search suggestions | Type partial code → suggestions appear (if enabled) | ☐ |
| 10 | Settings dialog | Configuración → Preferencias, change settings, save | ☐ |
| 11 | Window restore | Close and reopen → window position restored | ☐ |
| 12 | Clean exit | Close app → no crash, no orphaned processes | ☐ |

### Test Report Template

Copy [`docs/win7-test-report.md`](win7-test-report.md) and fill in results.

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|----------|
| `python.exe` crashes on launch | Missing KB4474419 (SHA-2) | Install KB4474419, reinstall Python 3.8.10 |
| `api-ms-win-core-path-l1-1-0.dll` error | Python 3.8.11+ or missing KB | Use Python 3.8.10 exactly, install KB4474419 |
| PyInstaller "failed to execute script" | Missing DLL or hook | Run `dumpbin /dependents` to find missing DLL |
| Qt platform plugin "windows" not found | Missing `platforms/qwindows.dll` | Check `dist/consulta-productos/platforms/` exists |
| `VCRUNTIME140.dll` not found | VS C++ 2019 not installed | Install `vc_redist.x64.exe` |
| PyInstaller EXE opens console | Missing `windowed` flag | Verify `.spec` has `console=False` |

## Related Files

| File | Purpose |
|------|---------|
| [`packaging/consulta-productos.spec`](../packaging/consulta-productos.spec) | PyInstaller spec with Win7 manifest |
| [`packaging/installer.iss`](../packaging/installer.iss) | Inno Setup installer script |
| [`packaging/build.sh`](../packaging/build.sh) | Build orchestrator |
| [`.env.example`](../.env.example) | Environment config template |
| [`docs/win7-test-report.md`](win7-test-report.md) | Test report template |

---

*Last updated: 2026-07-24 · Version 0.1.1*
