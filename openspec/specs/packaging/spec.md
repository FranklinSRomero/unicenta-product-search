# packaging Specification

## Purpose

Build pipeline producing a Windows standalone distribution: PyInstaller onedir bundle and Inno Setup installer, versioned and reproducible.

## Requirements

### FR-PKG-01: PyInstaller .spec

The system SHALL include a `packaging/consulta-productos.spec` configured for onedir mode with PyQt5 hooks, resource bundling, and Windows 7 compatibility manifest.

#### Scenario: Build produces onedir

- GIVEN the project is in a clean state (no dist/)
- WHEN `pyinstaller packaging/consulta-productos.spec` is run
- THEN a `dist/consulta-productos/` onedir SHALL be created
- AND it SHALL contain `consulta-productos.exe`, Qt DLLs, PyMySQL, rapidfuzz, resources/
- AND it SHALL execute without console window (windowed mode)

#### Scenario: Version injection

- GIVEN pyproject.toml defines version "0.1.0"
- WHEN the .spec is processed
- THEN the .exe SHALL have VERSIONINFO with FileVersion=0.1.0 and ProductVersion=0.1.0

### FR-PKG-02: Inno Setup .iss

The system SHALL include `packaging/installer.iss` that creates a single MSI/Setup.exe for end-user installation.

#### Scenario: Installer compiles and runs

- GIVEN PyInstaller onedir exists at dist/consulta-productos/
- WHEN `iscc packaging/installer.iss` is run
- THEN an installer.exe SHALL be produced at `dist/`
- AND installing it on a clean Windows VM SHALL place the app in %ProgramFiles%/ConsultaProductos
- AND the Start Menu shortcut SHALL launch the app

### FR-PKG-03: Build script

The system SHALL include `packaging/build.sh` (or build.bat) that orchestrates: clean, spec creation, PyInstaller, Inno Setup, and version stamping.

#### Scenario: One-command build

- GIVEN all dependencies installed
- WHEN `bash packaging/build.sh` runs
- THEN exit code SHALL be 0
- AND `dist/installer.exe` SHALL exist
- AND stdout SHALL log each step

### NFR-PKG-01: Reproducibility

Two identical source trees SHALL produce bitwise-identical onedir outputs (excluding timestamps).

### NFR-PKG-02: Size budget

The onedir SHALL be under 150 MB compressed for installer distribution.
