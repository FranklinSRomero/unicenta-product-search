"""Ventana principal con búsqueda, resultados y facetas."""
from __future__ import annotations

import logging
from typing import List, Optional

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtGui import QCloseEvent, QKeySequence
from PyQt5.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QMessageBox,
    QShortcut,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from consulta_productos.database import DatabaseConnection, ProductRepository
from consulta_productos.domain.catalog import CatalogSnapshot
from consulta_productos.domain.product import Product
from consulta_productos.domain.search_query import FilterState, SearchResult, SortMode
from consulta_productos.search import (
    AbbreviationExpander,
    ProtectedPatternMatcher,
    RankingPolicy,
    SearchEngine,
    SpellingAliasEngine,
    StopwordFilter,
    SynonymEngine,
    UseCaseEngine,
)
from consulta_productos.search.session_manager import SearchSessionManager
from consulta_productos.ui.widgets.facet_panel import FacetPanel
from consulta_productos.ui.widgets.result_view import ResultTableView
from consulta_productos.ui.widgets.search_bar import SearchBar

logger = logging.getLogger(__name__)

_WINDOW_TITLE = "Consulta de Productos"
_DEFAULT_WIDTH = 1200
_DEFAULT_HEIGHT = 800
_SETTINGS_ORG = "Frank"
_SETTINGS_APP = "ConsultaProductos"


class MainWindow(QMainWindow):
    """Ventana principal de la aplicación."""

    def __init__(self, db_connection: Optional[DatabaseConnection] = None) -> None:
        super().__init__()
        self.setWindowTitle(_WINDOW_TITLE)
        self.resize(_DEFAULT_WIDTH, _DEFAULT_HEIGHT)

        self._catalog: Optional[CatalogSnapshot] = None
        self._session_id: Optional[str] = None
        self._session_manager: Optional[SearchSessionManager] = None

        # Construir UI
        self._search_bar = SearchBar()
        self._result_view = ResultTableView()
        self._facet_panel = FacetPanel()
        self._status_label = QLabel("Inicializando...")
        self._count_label = QLabel("")
        self._time_label = QLabel("")

        self._setup_ui()
        self._setup_shortcuts()
        self._setup_connections()

        # Inicializar DB y catálogo
        if db_connection is not None:
            self._initialize(db_connection)

        # Restaurar geometría
        self._restore_geometry()

    # --- UI Setup ---

    def _setup_ui(self) -> None:
        """Construir layout de la ventana."""
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(6)

        # Barra de búsqueda
        main_layout.addWidget(self._search_bar)

        # Splitter: facetas | resultados
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._facet_panel)
        splitter.addWidget(self._result_view)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([260, 940])
        main_layout.addWidget(splitter, 1)

        # Barra de estado
        self._setup_status_bar()

        # Estado inicial
        self.update_status(0, 0.0)

    def _setup_status_bar(self) -> None:
        """Configurar barra de estado."""
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        status_bar.addWidget(self._status_label, 1)
        status_bar.addPermanentWidget(self._count_label)
        status_bar.addPermanentWidget(self._time_label)

    def _setup_shortcuts(self) -> None:
        """Configurar atajos de teclado."""
        QShortcut(QKeySequence("Ctrl+F"), self, self._search_bar.set_focus)
        QShortcut(QKeySequence("Escape"), self, self._search_bar.clear)
        QShortcut(QKeySequence("Ctrl+Q"), self, self.close)

    def _setup_connections(self) -> None:
        """Conectar señales entre widgets."""
        self._search_bar.search_requested.connect(self._on_search)
        self._facet_panel.filter_changed.connect(self._on_filter_changed)
        self._result_view.product_activated.connect(self._on_product_activated)

    # --- Inicialización ---

    def _initialize(self, db_connection: DatabaseConnection) -> None:
        """Cargar catálogo y crear motor de búsqueda."""
        try:
            self.set_status_message("Cargando catálogo...")
            QApplication.processEvents()

            repo = ProductRepository(db_connection, location_id="0")
            self._catalog = repo.build_catalog(version=1)

            engine = SearchEngine(
                catalog=self._catalog,
                synonyms=SynonymEngine(),
                spelling=SpellingAliasEngine(),
                abbrev=AbbreviationExpander(),
                stopwords=StopwordFilter(),
                use_cases=UseCaseEngine(),
                ranking=RankingPolicy(),
                protector=ProtectedPatternMatcher(),
            )

            self._session_manager = SearchSessionManager(engine=engine)
            self._session_manager.result_ready.connect(self._on_result_ready)
            self._session_manager.search_error.connect(self._on_search_error)
            self._session_id = self._session_manager.create_session()

            count = self._catalog.count
            self._count_label.setText(f"{count} productos")
            self._status_label.setText("Listo")
            logger.info("Catálogo cargado: %d productos", count)
        except Exception as e:
            logger.error("Error al inicializar: %s", e)
            self._status_label.setText("Error de inicialización")
            QMessageBox.critical(self, "Error", f"No se pudo cargar el catálogo:\n{e}")
            self._count_label.setText("Error")

    # --- Acciones de búsqueda ---

    def _on_search(self, query: str) -> None:
        """Manejar solicitud de búsqueda desde SearchBar."""
        if self._session_manager is None or self._session_id is None:
            return

        query = query.strip()
        if not query:
            self._result_view.set_products([])
            self.update_status(0, 0.0)
            return

        self._session_manager.search(
            session_id=self._session_id,
            query=query,
            filters=self._facet_panel.current_filter(),
            sort=SortMode.RELEVANCE,
        )

    def _on_filter_changed(self, filters: FilterState) -> None:
        """Manejar cambio de filtros."""
        query = self._search_bar.text.strip()
        if not query or self._session_manager is None or self._session_id is None:
            return

        self._session_manager.search(
            session_id=self._session_id,
            query=query,
            filters=filters,
            sort=SortMode.RELEVANCE,
        )

    def _on_result_ready(self, _session_id: str, result: SearchResult) -> None:
        """Manejar resultados de búsqueda."""
        if self._catalog is None:
            return

        products: List[Product] = []
        for idx in result.product_indices:
            p = self._catalog.get_product(idx)
            if p is not None:
                products.append(p)

        self._result_view.set_products(products)
        self.update_status(result.total_count, result.elapsed_ms)
        self._facet_panel.update_facets(result.facets)

    def _on_search_error(self, _session_id: str, error_msg: str) -> None:
        """Manejar error de búsqueda."""
        logger.error("Error en búsqueda: %s", error_msg)
        self._status_label.setText(f"Error: {error_msg}")

    def _on_product_activated(self, product: Product) -> None:
        """Manejar doble clic en producto."""
        logger.debug("Producto activado: %s - %s", product.code, product.name)
        # TODO: Mostrar detalle del producto

    # --- Estado ---

    def update_status(self, count: int, elapsed_ms: float = 0.0) -> None:
        """Actualizar barra de estado con conteo y tiempo."""
        if count > 0:
            self._status_label.setText("Listo")
            self._count_label.setText(f"{count} resultados")
            self._time_label.setText(f"{elapsed_ms:.1f} ms")
        else:
            self._status_label.setText("Sin resultados")
            self._count_label.setText("0 resultados")
            self._time_label.setText("")

    def set_status_message(self, message: str) -> None:
        """Actualizar barra de estado con mensaje de texto."""
        self._status_label.setText(message)

    # --- Geometría ---

    def _restore_geometry(self) -> None:
        """Restaurar geometría guardada."""
        settings = QSettings(_SETTINGS_ORG, _SETTINGS_APP)
        geometry = settings.value("window/geometry")
        state = settings.value("window/state")
        if geometry is not None:
            self.restoreGeometry(geometry)
        if state is not None:
            self.restoreState(state)

    def closeEvent(self, event: Optional[QCloseEvent]) -> None:  # noqa: N802
        """Guardar geometría al cerrar."""
        settings = QSettings(_SETTINGS_ORG, _SETTINGS_APP)
        settings.setValue("window/geometry", self.saveGeometry())
        settings.setValue("window/state", self.saveState())

        if self._session_manager is not None:
            self._session_manager.close_all()

        super().closeEvent(event)
