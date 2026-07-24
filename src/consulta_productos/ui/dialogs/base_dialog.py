"""Diálogo base compartido por todos los diálogos de la aplicación."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)

_BUTTON_SPEC = Dict[str, Any]
"""Tipo para especificar botones: {rol: QDialogButtonBox.ButtonRole, texto: str}."""


class _BaseDialog(QDialog):
    """Diálogo base con funcionalidad compartida.

    Proporciona:
    - _apply_stylesheet(): Aplica la hoja de estilos de la aplicación.
    - _setup_buttons(): Agrega botones estándar con roles.
    - center_on_parent(): Centra el diálogo sobre el widget padre.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(self.windowFlags() | Qt.Dialog)  # type: ignore[attr-defined]
        self.setModal(True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

    def center_on_parent(self) -> None:
        """Centrar el diálogo sobre el widget padre."""
        parent = self.parentWidget()
        if parent is not None:
            parent_rect = parent.frameGeometry()
            dialog_rect = self.frameGeometry()
            x = parent_rect.x() + (parent_rect.width() - dialog_rect.width()) // 2
            y = parent_rect.y() + (parent_rect.height() - dialog_rect.height()) // 2
            self.move(x, y)

    def _setup_buttons(
        self,
        buttons: Optional[List[_BUTTON_SPEC]] = None,
    ) -> QDialogButtonBox:
        """Crear un QDialogButtonBox a partir de una lista de especificaciones.

        Cada especificación es un dict con:
            - texto: str — texto del botón
            - rol: QDialogButtonBox.ButtonRole — rol del botón
            - conectado: Optional[callable] — slot a conectar a clicked

        Args:
            buttons: Lista de especificaciones de botones.
                Si es None, crea Ok + Cancel con roles estándar.

        Returns:
            QDialogButtonBox configurado.
        """
        if buttons is None:
            button_box = QDialogButtonBox(
                QDialogButtonBox.Ok | QDialogButtonBox.Cancel,
            )
            button_box.accepted.connect(self.accept)
            button_box.rejected.connect(self.reject)
        else:
            button_box = QDialogButtonBox()
            for spec in buttons:
                btn = button_box.addButton(
                    spec["texto"],
                    spec["rol"],
                )
                if "conectado" in spec and spec["conectado"] is not None:
                    if btn is not None:
                        btn.clicked.connect(spec["conectado"])
        return button_box

    def _setup_layout(
        self,
        content_widget: QWidget,
        button_box: QDialogButtonBox,
    ) -> None:
        """Configurar el layout vertical estándar: contenido + botones.

        Args:
            content_widget: Widget central con el contenido del diálogo.
            button_box: QDialogButtonBox con los botones de acción.
        """
        layout = QVBoxLayout(self)
        layout.addWidget(content_widget)
        layout.addSpacing(8)
        layout.addWidget(button_box)
        self.setLayout(layout)

    def _make_form_field(
        self,
        label: str,
        widget: QWidget,
    ) -> QWidget:
        """Crear un campo de formulario con layout horizontal.

        Args:
            label: Texto de la etiqueta.
            widget: Widget de entrada (QLineEdit, QComboBox, etc.).

        Returns:
            QWidget conteniendo label + widget en layout horizontal.
        """
        from PyQt5.QtWidgets import QFormLayout

        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(widget, 1)
        return row

    def _setup_standard_buttons(self) -> QDialogButtonBox:
        """Crear botones estándar Ok + Cancel.

        Returns:
            QDialogButtonBox con botones Ok y Cancel conectados.
        """
        return self._setup_buttons()
