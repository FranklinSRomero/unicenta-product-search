"""Pruebas unitarias para packaging/build_helpers.py.

Sigue TDD estricto: las pruebas se escriben primero, referenciando
código de producción que aún no existe (RED).
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from scripts.build_helpers import (
    get_build_artifact_name,
    get_dependencies_summary,
    get_pyinstaller_args,
    get_version,
    validate_pyproject_toml,
)


class TestGetVersion:
    """Pruebas para get_version()."""

    @pytest.mark.unit
    def test_returns_version_from_pyproject(self) -> None:
        """get_version debe leer version desde pyproject.toml en la raiz del proyecto."""
        # Usamos el pyproject.toml real del proyecto
        version = get_version()
        assert isinstance(version, str)
        # Version debe seguir semver basico: N.N.N
        parts = version.split(".")
        assert len(parts) == 3
        for p in parts:
            assert p.isdigit()

    @pytest.mark.unit
    def test_returns_known_version(self) -> None:
        """get_version debe devolver '0.1.0' para el proyecto actual."""
        version = get_version()
        assert version == "0.1.0"


class TestGetDependenciesSummary:
    """Pruebas para get_dependencies_summary()."""

    @pytest.mark.unit
    def test_returns_list_of_dicts(self) -> None:
        """get_dependencies_summary debe devolver lista de dict con name/version."""
        deps = get_dependencies_summary()
        assert isinstance(deps, list)
        assert len(deps) > 0
        for dep in deps:
            assert "name" in dep
            assert "version" in dep

    @pytest.mark.unit
    def test_includes_core_packages(self) -> None:
        """get_dependencies_summary debe incluir PyQt5 y pymysql."""
        deps = get_dependencies_summary()
        dep_names = [d["name"] for d in deps]
        assert "pyqt5" in dep_names, "PyQt5 debe estar entre las dependencias"
        assert "pymysql" in dep_names, "PyMySQL debe estar entre las dependencias"

    @pytest.mark.unit
    def test_rapidfuzz_is_present(self) -> None:
        """get_dependencies_summary debe incluir rapidfuzz."""
        deps = get_dependencies_summary()
        dep_names = [d["name"] for d in deps]
        assert "rapidfuzz" in dep_names, "rapidfuzz debe estar entre las dependencias"


class TestGetBuildArtifactName:
    """Pruebas para get_build_artifact_name()."""

    @pytest.mark.unit
    def test_returns_string_with_version(self) -> None:
        """get_build_artifact_name debe incluir la version en el nombre."""
        name = get_build_artifact_name("0.1.0")
        assert "0.1.0" in name
        assert name.endswith(".exe")

    @pytest.mark.unit
    def test_artifact_name_format(self) -> None:
        """get_build_artifact_name debe seguir el formato esperado."""
        name = get_build_artifact_name("1.2.3")
        assert name == "ConsultaProductos-1.2.3-Setup.exe"

    @pytest.mark.unit
    def test_artifact_name_with_dev_version(self) -> None:
        """get_build_artifact_name debe manejar versiones de desarrollo."""
        name = get_build_artifact_name("0.2.0-dev")
        assert name == "ConsultaProductos-0.2.0-dev-Setup.exe"


class TestGetPyInstallerArgs:
    """Pruebas para get_pyinstaller_args()."""

    @pytest.mark.unit
    def test_returns_list_of_args(self) -> None:
        """get_pyinstaller_args debe devolver una lista de argumentos."""
        args = get_pyinstaller_args()
        assert isinstance(args, list)
        assert len(args) > 0

    @pytest.mark.unit
    def test_includes_spec_path(self) -> None:
        """get_pyinstaller_args debe incluir la ruta al spec."""
        args = get_pyinstaller_args()
        # Buscar cualquier argumento que termine en .spec
        spec_args = [a for a in args if a.endswith(".spec")]
        assert len(spec_args) > 0, "Debe contener ruta a .spec"

    @pytest.mark.unit
    def test_includes_noconfirm_flag(self) -> None:
        """get_pyinstaller_args debe incluir --noconfirm."""
        args = get_pyinstaller_args()
        assert "--noconfirm" in args

    @pytest.mark.unit
    def test_includes_clean_flag(self) -> None:
        """get_pyinstaller_args debe incluir --clean."""
        args = get_pyinstaller_args()
        assert "--clean" in args


class TestValidatePyprojectToml:
    """Pruebas para validate_pyproject_toml()."""

    @pytest.mark.unit
    def test_valid_toml_returns_true(self) -> None:
        """validate_pyproject_toml debe devolver True para TOML valido."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write('[project]\nname = "test"\nversion = "1.0.0"\n')
            tmp_path = f.name
        try:
            result = validate_pyproject_toml(tmp_path)
            assert result is True
        finally:
            Path(tmp_path).unlink()

    @pytest.mark.unit
    def test_invalid_toml_returns_false(self) -> None:
        """validate_pyproject_toml debe devolver False para TOML invalido."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write("this is not valid [[toml {{{")
            tmp_path = f.name
        try:
            result = validate_pyproject_toml(tmp_path)
            assert result is False
        finally:
            Path(tmp_path).unlink()

    @pytest.mark.unit
    def test_nonexistent_file_returns_false(self) -> None:
        """validate_pyproject_toml debe devolver False si el archivo no existe."""
        result = validate_pyproject_toml("/nonexistent/pyproject.toml")
        assert result is False

    @pytest.mark.unit
    def test_missing_project_section_returns_false(self) -> None:
        """validate_pyproject_toml debe devolver False si falta [project]."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write('[build-system]\nrequires = ["setuptools"]\n')
            tmp_path = f.name
        try:
            result = validate_pyproject_toml(tmp_path)
            assert result is False
        finally:
            Path(tmp_path).unlink()
