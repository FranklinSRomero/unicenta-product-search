# Design: Windows 7 SP1 Compatibility

## Technical Approach

Python 3.8.10 (last CPython that officially supports Win7) + PyInstaller manifest with Win7 `supportedOS` GUID. DLL shim documentation for `api-ms-win-core-*` (installed via KB update or VC++ redist). Manual test protocol run on clean Win7 SP1 x64 VM.

## Architecture Decisions

### Decision: Python 3.8.10 NOT latest 3.8.x

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Python 3.8.10 | Last 3.8.x that officially supports Windows 7 SP1 | ✅ |
| Python 3.8.18+ | Security patches but Win7 support was dropped in 3.8.11 | ❌ |
| Python 3.12 + win7 compat layer | More features but untested with PyQt5 | ❌ |

**Rationale**: CPython 3.8.11+ dropped Windows 7 support (required `api-ms-win-core-path-l1-1-0.dll` from KB4474419). 3.8.10 is the last version that works on a clean Win7 SP1 without additional patches. PyQt5 5.15.10 also supports Win7.

### Decision: Application manifest, not external manifest file

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Embedded XML in .spec `manifest` param | Single file, no extra artifacts | ✅ |
| External `consulta-productos.exe.manifest` | Separate file, easy to edit but easy to lose | ❌ |

**Rationale**: PyInstaller spec supports `manifest` parameter for embedding. The manifest includes `supportedOS` GUID for Windows 7 and sets `requestedExecutionLevel="asInvoker"` (no UAC prompt). No `.exe.manifest` file to ship.

### Decision: `uac_admin=False` in PyInstaller spec

| Option | Tradeoff | Decision |
|--------|----------|----------|
| `uac_admin=False` (asInvoker) | No UAC prompt, runs as user | ✅ |
| `uac_admin=True` | Elevates always, extra permission prompt | ❌ |

**Rationale**: The app is a read-only product search tool — no admin privileges needed. Elevation would confuse users and fail silently on Win7 without a manifest.

## Data Flow

```
Win7 SP1 x64 VM Setup:
  1. Install Python 3.8.10 amd64 (uncheck py launcher)
  2. Install VS C++ 2019 Redistributable (vc_redist.x64.exe)
  3. Install KB4474419 (SHA-2 code signing support, if needed)
  4. Copy onedir from build host to VM
  5. Run consulta-productos.exe → verify:
      - Window appears (PyQt5 loads)
      - Connection dialog opens
      - DB connect (requires network to MariaDB)
      - Search returns results
      - Product detail dialog opens
      - App closes cleanly
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `packaging/consulta-productos.spec` | Modify | Add `manifest` parameter with Win7 supportedOS GUID; set `uac_admin=False` |
| `docs/windows7-build.md` | Create | Full Win7 build + test steps (see design 03) |
| `docs/win7-test-report.md` | Create | Template for manual test pass results |

## Interfaces / Contracts

```xml
<!-- Embedded manifest in PyInstaller .spec -->
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">
    <application>
      <!-- Windows 7 -->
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

## DLL Dependency Verification

| DLL | Source | Verified |
|-----|--------|----------|
| `python38.dll` | Python 3.8.10 install | In onedir by PyInstaller |
| `vcruntime140.dll` | VS C++ 2019 Redist | In onedir by PyInstaller |
| `api-ms-win-core-path-l1-1-0.dll` | KB4474419 or Win7 SP1 with latest updates | System32 |
| `Qt5Core.dll`, `Qt5Gui.dll`, `Qt5Widgets.dll` | PyQt5 5.15.10 | In onedir by PyInstaller |
| `pymysql` | Pure Python | Bundled as .pyc in onedir |

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| Manual | App launch on Win7 SP1 | Clean VM, no dev tools → run .exe, verify window appears |
| Manual | Connection dialog | Click configure, enter valid DB creds, verify connect succeeds |
| Manual | Search + results | Type query, verify facet panel, result table, and detail dialog work |
| Manual | Shutdown | Close app, verify no crash, no orphaned processes |
| Manual | DLL verification | Run `dumpbin /dependents consulta-productos.exe`, verify all DLLs present |
