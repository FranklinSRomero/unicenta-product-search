"""Helpers para el pipeline de empaquetado.

Proporciona funciones para extraer version, analizar dependencias
y generar artefactos de build de forma deterministica.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List


def _get_project_root() -> Path:
    """Obtener la raiz del proyecto (directorio que contiene scripts/).

    Returns:
        Path absoluto a la raiz del proyecto.
    """
    return Path(__file__).resolve().parent.parent


def _parse_toml_simple(raw: str) -> Dict[str, Any]:
    """Parsear TOML de forma simple para casos de uso comunes.

    Soporta: secciones [section], strings "value", arrays multi-linea,
    y valores clave = valor en una linea.

    Args:
        raw: Contenido del archivo TOML.

    Returns:
        Dict anidado con los valores parseados.
    """
    result: Dict[str, Any] = {}
    current_section: str = ""
    section_re = re.compile(r"^\[([A-Za-z0-9_.]+)\]$")
    kv_re = re.compile(r'^([A-Za-z0-9_]+)\s*=\s*"([^"]*)"\s*$')
    inline_array_re = re.compile(r'^([A-Za-z0-9_]+)\s*=\s*\[(.*)\]\s*$')
    multiline_array_re = re.compile(r'^([A-Za-z0-9_]+)\s*=\s*\[\s*$')
    array_end_re = re.compile(r"^(.*)\]\s*$")
    quote_re = re.compile(r'"([^"]*)"')

    # Estado para arrays multi-linea
    in_multiline_array: bool = False
    multiline_array_key: str = ""
    multiline_array_items: List[str] = []

    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # Si estamos dentro de un array multi-linea
        if in_multiline_array:
            end_m = array_end_re.match(line)
            if end_m:
                before_close = end_m.group(1).strip()
                if before_close:
                    for item in quote_re.findall(before_close):
                        multiline_array_items.append(item)
                # Finalizar el array
                parts = current_section.split(".")
                target = result
                for p in parts:
                    target = target.setdefault(p, {})
                target[multiline_array_key] = multiline_array_items
                in_multiline_array = False
                multiline_array_key = ""
                multiline_array_items = []
                continue
            else:
                # Linea dentro del array
                for item in quote_re.findall(line):
                    multiline_array_items.append(item)
                continue

        m = section_re.match(line)
        if m:
            current_section = m.group(1)
            continue

        if current_section:
            m = kv_re.match(line)
            if m:
                parts = current_section.split(".")
                target = result
                for p in parts:
                    target = target.setdefault(p, {})
                target[m.group(1)] = m.group(2)
                continue

            # Array en una sola linea
            m = inline_array_re.match(line)
            if m:
                key = m.group(1)
                raw_items = m.group(2).strip()
                items = []
                for item in quote_re.findall(raw_items):
                    items.append(item)
                parts = current_section.split(".")
                target = result
                for p in parts:
                    target = target.setdefault(p, {})
                target[key] = items
                continue

            # Array multi-linea (abre con [ en una linea)
            m = multiline_array_re.match(line)
            if m:
                in_multiline_array = True
                multiline_array_key = m.group(1)
                multiline_array_items = []
                continue

    return result


def _read_pyproject_toml() -> Dict[str, Any]:
    """Leer y parsear pyproject.toml.

    Returns:
        Dict con la estructura del pyproject.toml.
    """
    root = _get_project_root()
    toml_path = root / "pyproject.toml"
    if not toml_path.exists():
        return {}
    raw = toml_path.read_text(encoding="utf-8")
    return _parse_toml_simple(raw)


def get_version() -> str:
    """Obtener la version del proyecto desde pyproject.toml.

    Busca en [project] version = "X.Y.Z"

    Returns:
        Version como string (ej. "0.1.0").
    """
    data = _read_pyproject_toml()
    project = data.get("project", {})
    if isinstance(project, dict):
        version = project.get("version", "0.0.0")
        if isinstance(version, str):
            return version
    return "0.0.0"


def get_dependencies_summary() -> List[Dict[str, str]]:
    """Obtener resumen de dependencias desde pyproject.toml.

    Returns:
        Lista de dicts con "name" y "version" por dependencia.
    """
    data = _read_pyproject_toml()
    project = data.get("project", {})
    if not isinstance(project, dict):
        return []

    deps_raw = project.get("dependencies", [])
    if not isinstance(deps_raw, list):
        return []

    deps: List[Dict[str, str]] = []
    for dep_str in deps_raw:
        if not isinstance(dep_str, str):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)\s*(==|>=|<=|!=|~=)\s*(.+)$", dep_str)
        if m:
            deps.append({"name": m.group(1).lower(), "version": m.group(3).strip()})
        else:
            m2 = re.match(r"^([A-Za-z0-9_.-]+)\s*$", dep_str)
            if m2:
                deps.append({"name": m2.group(1).lower(), "version": "*"})
    return deps


def get_build_artifact_name(version: str) -> str:
    """Generar el nombre del instalador.

    Args:
        version: Version del proyecto (ej. "0.1.0").

    Returns:
        Nombre del archivo instalador (ej. "ConsultaProductos-0.1.0-Setup.exe").
    """
    return f"ConsultaProductos-{version}-Setup.exe"


def get_pyinstaller_args(
    spec_path: str = "",
    noconfirm: bool = True,
    clean: bool = True,
) -> List[str]:
    """Obtener argumentos para el comando pyinstaller.

    Args:
        spec_path: Ruta al archivo .spec. Por defecto busca en packaging/.
        noconfirm: Incluir flag --noconfirm.
        clean: Incluir flag --clean.

    Returns:
        Lista de argumentos CLI para pyinstaller.
    """
    if not spec_path:
        root = _get_project_root()
        spec_path = str(root / "packaging" / "consulta-productos.spec")

    args = [spec_path]
    if noconfirm:
        args.append("--noconfirm")
    if clean:
        args.append("--clean")
    return args


def validate_pyproject_toml(path: str) -> bool:
    """Validar que un archivo TOML tenga la estructura esperada.

    Verifica:
    - El archivo existe
    - Se puede parsear como TOML
    - Tiene seccion [project]

    Args:
        path: Ruta al archivo pyproject.toml.

    Returns:
        True si el archivo es valido, False en caso contrario.
    """
    toml_path = Path(path)
    if not toml_path.exists():
        return False

    try:
        raw = toml_path.read_text(encoding="utf-8")
        data = _parse_toml_simple(raw)
        project = data.get("project")
        if not isinstance(project, dict):
            return False
        version = project.get("version")
        if not isinstance(version, str) or not version.strip():
            return False
        return True
    except Exception:
        return False
