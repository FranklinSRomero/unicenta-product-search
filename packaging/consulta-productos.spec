# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec para ConsultaProductos.

Modo: onedir (directorio con DLLs), windowed (sin consola).
Incluye: recursos, hooks PyQt5, manifest Windows 7.
Version inyectada desde pyproject.toml.
"""
from __future__ import annotations

import sys
from pathlib import Path

# --- Rutas del proyecto ---
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_SRC_DIR = _PROJECT_ROOT / "src"
_RESOURCES_DIR = _PROJECT_ROOT / "resources"

# --- Version desde pyproject.toml ---
sys.path.insert(0, str(_PROJECT_ROOT))
from scripts.build_helpers import get_version  # noqa: E402

_VERSION = get_version()

# --- Block cipher key (randomizada en cada build) ---
block_cipher = None

# --- Datas: recursos de la aplicacion ---
_datas: list[tuple[str, str]] = []

if _RESOURCES_DIR.exists():
    for entry in _RESOURCES_DIR.iterdir():
        if entry.is_file():
            _datas.append((str(entry), "resources"))
        elif entry.is_dir():
            for f in entry.rglob("*"):
                if f.is_file():
                    _datas.append((str(f), f"resources/{entry.name}"))

# --- Hidden imports: modulos que PyInstaller no detecta automaticamente ---
_hiddenimports = [
    "pymysql",
    "rapidfuzz",
    "PyQt5.sip",
    "PyQt5.QtCore",
    "PyQt5.QtWidgets",
    "PyQt5.QtGui",
    "PyQt5.QtNetwork",
]

# --- Win7 manifest XML embebido ---
_WIN7_MANIFEST = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">\n'
    "  <assemblyIdentity\n"
    '    type="win32"\n'
    '    name="ConsultaProductos"\n'
    '    version="{version}.0"\n'
    '    processorArchitecture="*"\n'
    "  />\n"
    "  <dependency>\n"
    "    <dependentAssembly>\n"
    "      <assemblyIdentity\n"
    '        type="win32"\n'
    '        name="Microsoft.Windows.Common-Controls"\n'
    '        version="6.0.0.0"\n'
    '        processorArchitecture="*"\n'
    '        publicKeyToken="6595b64144ccf1df"\n'
    '        language="*"\n'
    "      />\n"
    "    </dependentAssembly>\n"
    "  </dependency>\n"
    '  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3">\n'
    "    <security>\n"
    "      <requestedPrivileges>\n"
    '        <requestedExecutionLevel level="asInvoker" uiAccess="false"/>\n'
    "      </requestedPrivileges>\n"
    "    </security>\n"
    "  </trustInfo>\n"
    '  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">\n'
    "    <application>\n"
    "      <!-- Windows 7 -->\n"
    '      <supportedOS Id="{{35138b9a-5d96-4fbd-8e2d-a2440225f93a}}"/>\n'
    "      <!-- Windows 8 -->\n"
    '      <supportedOS Id="{{4a2f28e3-53b9-4441-ba9c-d69d4a4a6e38}}"/>\n'
    "      <!-- Windows 10 -->\n"
    '      <supportedOS Id="{{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}}"/>\n'
    "    </application>\n"
    "  </compatibility>\n"
    "</assembly>\n"
).format(version=_VERSION)

# --- Exe version info ---
_version_info = (
    ("FileVersion", _VERSION),
    ("ProductVersion", _VERSION),
    ("FileDescription", "ConsultaProductos - Consulta inteligente de productos"),
    ("LegalCopyright", "(c) 2024"),
    ("OriginalFilename", "consulta-productos.exe"),
    ("InternalName", "consulta-productos"),
    ("ProductName", "ConsultaProductos"),
)

# --- PyInstaller Analysis ---
a = Analysis(
    [str(_SRC_DIR / "consulta_productos" / "__main__.py")],
    pathex=[str(_SRC_DIR)],
    binaries=[],
    datas=_datas,
    hiddenimports=_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    optimize=0,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="consulta-productos",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Sin consola (windowed mode)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(_RESOURCES_DIR / "icons" / "app.svg"),
    uac_admin=False,  # Sin elevacion de privilegios
    manifest=_WIN7_MANIFEST,
    version=_version_info,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="consulta-productos",
)
