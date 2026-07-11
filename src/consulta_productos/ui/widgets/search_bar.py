"""Barra de búsqueda con debounce."""
from __future__ import annotations

from typing import Optional

from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QLineEdit, QToolButton, QWidget


class SearchBar(QWidget):
    """Barra de búsqueda con icono, placeholder y debounce de 200ms."""

    search_requested = pyqtSignal(str)  # query text

    def __init__(
        self,
        debounce_ms: int = 200,
        placeholder: str = "Buscar productos por nombre, código o referencia...",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._debounce_ms = debounce_ms

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._input = QLineEdit()
        self._input.setPlaceholderText(placeholder)
        layout.addWidget(self._input)

        self._clear_btn = QToolButton()
        self._clear_btn.setText("✕")
        self._clear_btn.setVisible(False)
        self._clear_btn.setToolTip("Limpiar búsqueda")
        layout.addWidget(self._clear_btn)

        # Debounce timer
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._emit_search)

        # Conexiones
        self._input.textChanged.connect(self._on_text_changed)
        self._clear_btn.clicked.connect(self.clear)

    def clear(self) -> None:
        """Limpiar el campo de búsqueda."""
        self._input.clear()

    @property
    def text(self) -> str:
        return self._input.text()

    def set_text(self, text: str) -> None:
        self._input.setText(text)

    def set_focus(self) -> None:
        self._input.setFocus()
        self._input.selectAll()

    # --- Internos ---

    def _on_text_changed(self, text: str) -> None:
        self._clear_btn.setVisible(bool(text))
        self._timer.stop()
        self._timer.start(self._debounce_ms)

    def _emit_search(self) -> None:
        self.search_requested.emit(self._input.text())
