# win7-compat Specification

## Purpose

Windows 7 SP1 compatibility artifacts: Python 3.8.10 bundle, DLL manifest, VM test protocol, required shims for PyQt5 on legacy OS.

## Requirements

### FR-WIN-01: Python 3.8.10 manifest

The system SHALL document the exact Python 3.8.10 build required for Windows 7 SP1 compatibility.

#### Scenario: Developer identifies compatible Python build

- GIVEN the developer reads docs/windows7-build.md
- THEN they SHALL find the exact Python 3.8.10 download URL (python.org, Windows x86-64 executable installer)
- AND the manifest SHALL specify `python-3.8.10-amd64.exe` (the last 3.8.x that officially supports Windows 7)
- AND SHALL include instructions to uncheck "py launcher" during install to avoid Win7 incompatibility

### FR-WIN-02: DLL dependency verification

The system SHALL document all required VC++ redistributable DLLs for PyQt5 on Windows 7 SP1.

#### Scenario: Dependencies verified

- GIVEN a built onedir on a Win7 SP1 VM
- WHEN the developer runs `dumpbin /dependents consulta-productos.exe` or Dependency Walker
- THEN SHALL verify that all required DLLs are present in the onedir
- AND SHALL document missing DLLs (e.g., `api-ms-win-*` shims) and their resolution

### FR-WIN-03: VM test protocol

The system SHALL provide a test protocol document for manual Win7 SP1 verification.

#### Scenario: Manual test pass

- GIVEN a Windows 7 SP1 x64 VM with Python 3.8.10 and no dev tools
- WHEN the developer follows the test protocol
- THEN they SHALL verify: app launches, DB connection dialog appears, search returns results, facets work, product detail dialog opens, app closes cleanly
- AND SHALL log results in `docs/win7-test-report.md`

### FR-WIN-04: Compatibility shims

The system SHALL apply PyInstaller `.spec` modifications for Win7: `manifest` parameter with `supportedOS Id='{35138b9a-5d96-4fbd-8e2d-a2440225f93a}'` for Windows 7 GUID.

#### Scenario: Win7 manifest injected

- GIVEN the .spec file in packaging/
- WHEN inspected
- THEN it SHALL contain the Windows 7 `supportedOS` GUID in the manifest
- AND SHALL set `uac_admin=False` to avoid UAC elevation prompt

### NFR-WIN-01: Test environment isolation

The Win7 VM SHALL have no IDE, no dev tools, and no Python debugging packages — pure end-user environment.
