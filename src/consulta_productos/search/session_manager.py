"""Gestor de sesiones de búsqueda con QThreadPool y debounce."""
from __future__ import annotations

import logging
import traceback
from typing import Dict, Optional

from PyQt5.QtCore import QObject, QRunnable, QThreadPool, QTimer, pyqtSignal

from consulta_productos.domain.search_query import FilterState, SearchRequest, SearchResult, SortMode
from consulta_productos.search.engine import SearchEngine
from consulta_productos.search.session import SearchSession

logger = logging.getLogger(__name__)

_MAX_SESSIONS = 20
_DEBOUNCE_MS = 200
_MAX_WORKERS = 2


class SearchTaskSignals(QObject):
    """Señales para SearchTask (QRunnable no puede tener signals directamente)."""

    finished = pyqtSignal(str, SearchResult)  # session_id, result
    error = pyqtSignal(str, str)              # session_id, error_message


class SearchTask(QRunnable):
    """Tarea de búsqueda ejecutada en QThreadPool."""

    def __init__(
        self,
        engine: SearchEngine,
        request: SearchRequest,
        task_id: str,
    ) -> None:
        super().__init__()
        self._engine = engine
        self._request = request
        self._task_id = task_id
        self.signals = SearchTaskSignals()

    @property
    def task_id(self) -> str:
        return self._task_id

    def run(self) -> None:
        """Ejecutar búsqueda. Llamado desde QThreadPool."""
        try:
            result = self._engine.search(self._request)
            self.signals.finished.emit(self._request.session_id, result)
        except Exception as e:
            logger.error("Error en búsqueda: %s", traceback.format_exc())
            self.signals.error.emit(self._request.session_id, str(e))


class SearchSessionManager(QObject):
    """Gestiona múltiples sesiones de búsqueda con threading y debounce.

    - QThreadPool con max 2 workers concurrentes.
    - Debounce de 200ms antes de ejecutar búsqueda.
    - Máximo 20 sesiones concurrentes.
    """

    result_ready = pyqtSignal(str, SearchResult)   # session_id, result
    search_error = pyqtSignal(str, str)             # session_id, error_message
    session_created = pyqtSignal(str)               # session_id
    session_closed = pyqtSignal(str)                # session_id

    def __init__(
        self,
        engine: SearchEngine,
        max_sessions: int = _MAX_SESSIONS,
        debounce_ms: int = _DEBOUNCE_MS,
        max_workers: int = _MAX_WORKERS,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._engine = engine
        self._max_sessions = max_sessions
        self._debounce_ms = debounce_ms

        self._sessions: Dict[str, SearchSession] = {}
        self._pending: Dict[str, SearchTask] = {}
        self._debounce_timers: Dict[str, QTimer] = {}
        self._next_id: int = 1
        self._request_counter: int = 0

        # Thread pool
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(max_workers)

    # --- API pública ---

    def create_session(self) -> str:
        """Crear nueva sesión y devolver su ID."""
        if len(self._sessions) >= self._max_sessions:
            # Cerrar la sesión más antigua
            oldest_id = min(
                self._sessions.keys(),
                key=lambda sid: self._sessions[sid].created_at,
            )
            self.close_session(oldest_id)

        session_id = f"s{self._next_id:04d}"
        self._next_id += 1
        self._sessions[session_id] = SearchSession(session_id=session_id)
        logger.info("Sesión creada: %s", session_id)
        self.session_created.emit(session_id)
        return session_id

    def close_session(self, session_id: str) -> None:
        """Cerrar una sesión."""
        if session_id in self._sessions:
            self._cancel_pending(session_id)
            self._debounce_timers.pop(session_id, None)
            del self._sessions[session_id]
            logger.info("Sesión cerrada: %s", session_id)
            self.session_closed.emit(session_id)

    def search(
        self,
        session_id: str,
        query: str,
        filters: Optional[FilterState] = None,
        sort: SortMode = SortMode.RELEVANCE,
    ) -> None:
        """Solicitar búsqueda con debounce de 200ms."""
        session = self._sessions.get(session_id)
        if session is None:
            logger.warning("Sesión no encontrada: %s", session_id)
            return

        self._request_counter += 1
        request = SearchRequest(
            session_id=session_id,
            request_version=self._request_counter,
            catalog_version=self._engine._catalog.version,
            query=query,
            filters=filters or session.filters,
            sort_mode=sort,
        )

        # Actualizar sesión
        session.current_request = request
        if filters is not None:
            session.filters = filters
        session.sort_mode = sort

        # Crear timer de debounce per-sesión si no existe
        if session_id not in self._debounce_timers:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda sid=session_id: self._flush_pending(sid))
            self._debounce_timers[session_id] = timer

        # Debounce per-sesión: reiniciar timer
        self._debounce_timers[session_id].start(self._debounce_ms)

    def cancel_pending(self, session_id: str) -> None:
        """Cancelar búsqueda pendiente para una sesión."""
        self._cancel_pending(session_id)

    def get_session(self, session_id: str) -> Optional[SearchSession]:
        """Obtener sesión por ID."""
        return self._sessions.get(session_id)

    def get_session_count(self) -> int:
        return len(self._sessions)

    def close_all(self) -> None:
        """Cerrar todas las sesiones."""
        for sid in list(self._sessions.keys()):
            self.close_session(sid)

    # --- Internos ---

    def _cancel_pending(self, session_id: str) -> None:
        """Cancelar tarea pendiente de una sesión."""
        if session_id in self._pending:
            del self._pending[session_id]
        timer = self._debounce_timers.get(session_id)
        if timer is not None:
            timer.stop()

    def _flush_pending(self, session_id: str) -> None:
        """Ejecutar la búsqueda pendiente tras el debounce."""
        session = self._sessions.get(session_id)
        if session is None or session.current_request is None:
            return

        # Si ya hay una tarea pendiente para esta sesión, reemplazarla
        self._cancel_pending(session_id)

        request = session.current_request
        task_id = f"{session_id}_v{request.request_version}"
        task = SearchTask(engine=self._engine, request=request, task_id=task_id)
        self._pending[session_id] = task

        # Conectar signals temporales
        task.signals.finished.connect(self._on_task_finished)
        task.signals.error.connect(self._on_task_error)

        logger.debug("Encolando búsqueda: %s query='%s'", task_id, request.query)
        self._pool.start(task)

    def _on_task_finished(self, session_id: str, result: SearchResult) -> None:
        """Procesar resultado de tarea completada."""
        task = self._pending.pop(session_id, None)
        if task is None:
            # Tarea cancelada o sesión cerrada
            return

        session = self._sessions.get(session_id)
        if session is not None and session.current_request is not None:
            session.push_history(session.current_request, result)

        self.result_ready.emit(session_id, result)

    def _on_task_error(self, session_id: str, error_msg: str) -> None:
        """Procesar error de tarea."""
        self._pending.pop(session_id, None)
        logger.error("Error en sesión %s: %s", session_id, error_msg)
        self.search_error.emit(session_id, error_msg)


