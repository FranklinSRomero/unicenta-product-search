"""Pruebas del almacenamiento seguro de la contraseña de base de datos."""
from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

import pytest
from consulta_productos.config.settings import AppConfig, DatabaseConfig


class FakeCredentialStore:
    """Almacén de credenciales controlado para pruebas."""

    def __init__(self, password: Optional[str] = None, available: bool = True) -> None:
        self.password = password
        self.available = available
        self.saved: List[str] = []
        self.deleted = 0

    def load_password(self) -> Optional[str]:
        return self.password

    def save_password(self, password: str) -> None:
        self.saved.append(password)
        self.password = password

    def delete_password(self) -> None:
        self.deleted += 1
        self.password = None


@pytest.mark.unit
def test_load_restores_password_from_secure_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """La contraseña recordada debe recuperarse sin estar en config.json."""
    config = AppConfig()
    monkeypatch.setenv("APPDATA", str(tmp_path))
    config.config_dir.mkdir(parents=True)
    config.config_file.write_text(
        json.dumps({
            "host": "db.local",
            "database": "catalogo",
            "user": "consulta",
            "remember_password": True,
        }),
        encoding="utf-8",
    )
    store = FakeCredentialStore(password="secreto-seguro")
    monkeypatch.setattr(config, "_create_credential_store", lambda: store)

    config.load()

    assert config.database.password == "secreto-seguro"
    assert "secreto-seguro" not in config.config_file.read_text(encoding="utf-8")


@pytest.mark.unit
def test_environment_password_has_priority_over_secure_store(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DB_PASSWORD debe conservar prioridad para despliegues administrados."""
    config = AppConfig()
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("DB_PASSWORD", "desde-entorno")
    store = FakeCredentialStore(password="desde-almacen")
    monkeypatch.setattr(config, "_create_credential_store", lambda: store)

    config.load()

    assert config.database.password == "desde-entorno"


@pytest.mark.unit
def test_save_never_writes_plaintext_password(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """El JSON de configuración nunca debe contener la contraseña."""
    config = AppConfig(
        database=DatabaseConfig(
            host="db.local",
            database="catalogo",
            user="consulta",
            password="no-debe-aparecer",
            remember_password=True,
        )
    )
    monkeypatch.setenv("APPDATA", str(tmp_path))

    config.save()

    raw = config.config_file.read_text(encoding="utf-8")
    assert "no-debe-aparecer" not in raw
    assert json.loads(raw)["remember_password"] is True


@pytest.mark.unit
def test_remember_database_password_uses_secure_store(monkeypatch: pytest.MonkeyPatch) -> None:
    """Una conexión aceptada debe persistir la clave en el almacén seguro."""
    config = AppConfig(
        database=DatabaseConfig(password="clave", remember_password=True)
    )
    store = FakeCredentialStore()
    monkeypatch.setattr(config, "_create_credential_store", lambda: store)

    result = config.remember_database_password()

    assert result is True
    assert store.saved == ["clave"]
    assert store.deleted == 0


@pytest.mark.unit
def test_disabling_remember_password_deletes_saved_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """Desmarcar recordar contraseña debe eliminar la credencial anterior."""
    config = AppConfig(
        database=DatabaseConfig(password="temporal", remember_password=False)
    )
    store = FakeCredentialStore(password="anterior")
    monkeypatch.setattr(config, "_create_credential_store", lambda: store)

    result = config.remember_database_password()

    assert result is True
    assert store.saved == []
    assert store.deleted == 1


@pytest.mark.unit
def test_unavailable_store_does_not_write_plaintext_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sin almacén seguro no debe degradarse silenciosamente a texto plano."""
    config = AppConfig(
        database=DatabaseConfig(password="clave", remember_password=True)
    )
    store = FakeCredentialStore(available=False)
    monkeypatch.setattr(config, "_create_credential_store", lambda: store)

    result = config.remember_database_password()

    assert result is False
    assert store.saved == []

@pytest.mark.unit
def test_linux_store_sends_secret_through_stdin(monkeypatch: pytest.MonkeyPatch) -> None:
    """El secreto no debe formar parte de los argumentos visibles del proceso."""
    import subprocess

    from consulta_productos.config.credential_store import LinuxSecretServiceCredentialStore

    captured: dict = {}

    def fake_run(command: list, **kwargs: object) -> subprocess.CompletedProcess[str]:
        captured["command"] = command
        captured["input"] = kwargs.get("input")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    store = LinuxSecretServiceCredentialStore(executable="/usr/bin/secret-tool")

    store.save_password("clave-muy-secreta")

    assert captured["input"] == "clave-muy-secreta"
    assert "clave-muy-secreta" not in captured["command"]


@pytest.mark.unit
def test_windows_store_file_contains_only_protected_payload(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """El archivo local de Windows no debe contener el secreto en texto plano."""
    from consulta_productos.config.credential_store import WindowsDpapiCredentialStore

    store = WindowsDpapiCredentialStore(tmp_path)
    monkeypatch.setattr(store, "_protect", lambda value: b"protected:" + value[::-1])
    monkeypatch.setattr(
        store,
        "_unprotect",
        lambda value: value[len(b"protected:"):][::-1],
    )

    store.save_password("clave-visible-no")

    raw = (tmp_path / "credentials.dat").read_bytes()
    assert b"clave-visible-no" not in raw
    assert store.load_password() == "clave-visible-no"
