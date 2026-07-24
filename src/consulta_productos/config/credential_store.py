"""Almacenamiento de credenciales sin texto plano.

Windows usa DPAPI, disponible desde Windows XP y vinculada al usuario actual.
Linux usa Secret Service mediante ``secret-tool`` cuando está instalado.
La aplicación nunca degrada automáticamente a guardar la contraseña en JSON.
"""
from __future__ import annotations

import ctypes
import logging
import shutil
import subprocess
import sys
from ctypes import wintypes
from pathlib import Path
from typing import Any, List, Optional, Protocol, Tuple, cast

logger = logging.getLogger(__name__)

_SECRET_ATTRIBUTE_APP = "ConsultaProductos"
_SECRET_ATTRIBUTE_PURPOSE = "database-password"
_DPAPI_FILENAME = "credentials.dat"
_DPAPI_MAGIC = b"CPWD1\x00"
_CRYPTPROTECT_UI_FORBIDDEN = 0x01


def _windows_error() -> OSError:
    """Crear el error de la última llamada Win32 sin importarlo fuera de Windows."""
    win_error = getattr(ctypes, "WinError")  # noqa: B009
    get_last_error = getattr(ctypes, "get_last_error")  # noqa: B009
    return cast(OSError, win_error(get_last_error()))


class CredentialStoreError(RuntimeError):
    """Error al leer o escribir una credencial protegida."""


class CredentialStore(Protocol):
    """Contrato mínimo de un almacén seguro de credenciales."""

    @property
    def available(self) -> bool:
        """Indicar si el backend seguro está disponible."""

    def load_password(self) -> Optional[str]:
        """Recuperar la contraseña guardada o ``None`` si no existe."""

    def save_password(self, password: str) -> None:
        """Guardar la contraseña en el almacén seguro."""

    def delete_password(self) -> None:
        """Eliminar la contraseña recordada, si existe."""


class UnavailableCredentialStore:
    """Backend explícitamente no disponible; nunca persiste secretos."""

    @property
    def available(self) -> bool:
        return False

    def load_password(self) -> Optional[str]:
        return None

    def save_password(self, password: str) -> None:
        del password
        raise CredentialStoreError("No hay un almacén seguro de credenciales disponible")

    def delete_password(self) -> None:
        return


class _DataBlob(ctypes.Structure):
    """Estructura DATA_BLOB utilizada por DPAPI."""

    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
    ]


def _make_blob(data: bytes) -> Tuple[_DataBlob, Any]:
    """Crear un DATA_BLOB manteniendo vivo el búfer de entrada."""
    buffer = ctypes.create_string_buffer(data)
    blob = _DataBlob(
        len(data),
        ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)),
    )
    return blob, buffer


class WindowsDpapiCredentialStore:
    """Protege el secreto con Windows Data Protection API (DPAPI)."""

    def __init__(self, config_dir: Path) -> None:
        self._path = config_dir / _DPAPI_FILENAME

    @property
    def available(self) -> bool:
        return sys.platform == "win32"

    def load_password(self) -> Optional[str]:
        if not self._path.exists():
            return None

        payload = self._path.read_bytes()
        if not payload.startswith(_DPAPI_MAGIC):
            raise CredentialStoreError("El archivo de credenciales tiene un formato desconocido")

        protected = payload[len(_DPAPI_MAGIC):]
        if not protected:
            return None
        clear = self._unprotect(protected)
        try:
            return clear.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise CredentialStoreError("La credencial protegida no contiene texto UTF-8 válido") from exc

    def save_password(self, password: str) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        protected = self._protect(password.encode("utf-8"))
        temporary = self._path.with_suffix(".tmp")
        temporary.write_bytes(_DPAPI_MAGIC + protected)
        try:
            temporary.chmod(0o600)
        except OSError:
            pass
        temporary.replace(self._path)

    def delete_password(self) -> None:
        try:
            self._path.unlink()
        except FileNotFoundError:
            pass

    @staticmethod
    def _load_dpapi_libraries() -> Tuple[Any, Any]:
        """Cargar DPAPI con firmas explícitas, también en Windows de 64 bits."""
        crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)  # type: ignore[attr-defined]
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]

        crypt32.CryptProtectData.argtypes = [
            ctypes.POINTER(_DataBlob),
            wintypes.LPCWSTR,
            ctypes.POINTER(_DataBlob),
            wintypes.LPVOID,
            wintypes.LPVOID,
            wintypes.DWORD,
            ctypes.POINTER(_DataBlob),
        ]
        crypt32.CryptProtectData.restype = wintypes.BOOL
        crypt32.CryptUnprotectData.argtypes = [
            ctypes.POINTER(_DataBlob),
            ctypes.POINTER(wintypes.LPWSTR),
            ctypes.POINTER(_DataBlob),
            wintypes.LPVOID,
            wintypes.LPVOID,
            wintypes.DWORD,
            ctypes.POINTER(_DataBlob),
        ]
        crypt32.CryptUnprotectData.restype = wintypes.BOOL
        kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
        kernel32.LocalFree.restype = wintypes.HLOCAL
        return crypt32, kernel32

    @staticmethod
    def _protect(clear: bytes) -> bytes:
        input_blob, input_buffer = _make_blob(clear)
        output_blob = _DataBlob()
        crypt32, kernel32 = WindowsDpapiCredentialStore._load_dpapi_libraries()

        success = crypt32.CryptProtectData(
            ctypes.byref(input_blob),
            "ConsultaProductos database password",
            None,
            None,
            None,
            _CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(output_blob),
        )
        # Mantener viva la memoria apuntada por input_blob durante la llamada.
        _ = input_buffer
        if not success:
            raise CredentialStoreError(str(_windows_error()))

        try:
            return ctypes.string_at(output_blob.pbData, output_blob.cbData)
        finally:
            kernel32.LocalFree(output_blob.pbData)

    @staticmethod
    def _unprotect(protected: bytes) -> bytes:
        input_blob, input_buffer = _make_blob(protected)
        output_blob = _DataBlob()
        crypt32, kernel32 = WindowsDpapiCredentialStore._load_dpapi_libraries()

        success = crypt32.CryptUnprotectData(
            ctypes.byref(input_blob),
            None,
            None,
            None,
            None,
            _CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(output_blob),
        )
        # Mantener viva la memoria apuntada por input_blob durante la llamada.
        _ = input_buffer
        if not success:
            raise CredentialStoreError(str(_windows_error()))

        try:
            return ctypes.string_at(output_blob.pbData, output_blob.cbData)
        finally:
            kernel32.LocalFree(output_blob.pbData)


class LinuxSecretServiceCredentialStore:
    """Usa el llavero Secret Service del escritorio mediante ``secret-tool``."""

    def __init__(self, executable: Optional[str] = None) -> None:
        self._executable = executable or shutil.which("secret-tool")

    @property
    def available(self) -> bool:
        return self._executable is not None

    def load_password(self) -> Optional[str]:
        if self._executable is None:
            return None
        result = self._run(
            [
                self._executable,
                "lookup",
                "application",
                _SECRET_ATTRIBUTE_APP,
                "purpose",
                _SECRET_ATTRIBUTE_PURPOSE,
            ],
            check=False,
        )
        if result.returncode != 0:
            return None
        password = result.stdout.rstrip("\r\n")
        return password or None

    def save_password(self, password: str) -> None:
        if self._executable is None:
            raise CredentialStoreError("secret-tool no está instalado")
        self._run(
            [
                self._executable,
                "store",
                "--label=ConsultaProductos - Base de datos",
                "application",
                _SECRET_ATTRIBUTE_APP,
                "purpose",
                _SECRET_ATTRIBUTE_PURPOSE,
            ],
            input_text=password,
            check=True,
        )

    def delete_password(self) -> None:
        if self._executable is None:
            return
        self._run(
            [
                self._executable,
                "clear",
                "application",
                _SECRET_ATTRIBUTE_APP,
                "purpose",
                _SECRET_ATTRIBUTE_PURPOSE,
            ],
            check=False,
        )

    @staticmethod
    def _run(
        command: List[str],
        *,
        input_text: Optional[str] = None,
        check: bool,
    ) -> subprocess.CompletedProcess[str]:
        try:
            result = subprocess.run(
                command,
                input=input_text,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise CredentialStoreError(f"No se pudo acceder al llavero del sistema: {exc}") from exc

        if check and result.returncode != 0:
            detail = result.stderr.strip() or "error desconocido"
            raise CredentialStoreError(f"El llavero del sistema rechazó la operación: {detail}")
        return result


def create_credential_store(config_dir: Path) -> CredentialStore:
    """Crear el backend seguro apropiado para el sistema operativo."""
    if sys.platform == "win32":
        return WindowsDpapiCredentialStore(config_dir)
    if sys.platform.startswith("linux"):
        store = LinuxSecretServiceCredentialStore()
        if store.available:
            return store
    logger.info("No hay un almacén seguro de credenciales disponible en esta plataforma")
    return UnavailableCredentialStore()
