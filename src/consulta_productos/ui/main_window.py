"""Ventana principal con búsqueda, resultados y facetas."""
from __future__ import annotations

import logging
from typing import List, Optional

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtGui import QCloseEvent, QKeySequence
from PyQt5.QtWidgets import (
    QAction,
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QShortcut,
    QSplitter,
    QStatusBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from consulta_productos.config.settings import DatabaseConfig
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
from consulta_productos.ui.dialogs import (
    AboutDialog,
    ConnectionDialog,
    ProductDetailDialog,
    SettingsDialog,
)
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
        self._purchase_price_toggle = QToolButton()
        self._purchase_price_toggle.setText("👁 Precio compra")
        self._purchase_price_toggle.setCheckable(True)
        self._purchase_price_toggle.setChecked(False)
        self._purchase_price_toggle.setToolTip(
            "Mostrar temporalmente la columna de precio de compra"
        )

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

        # Barra de búsqueda y control de información sensible
        search_row = QHBoxLayout()
        search_row.addWidget(self._search_bar, 1)
        search_row.addWidget(self._purchase_price_toggle)
        main_layout.addLayout(search_row)

        # Splitter: facetas | resultados
        splitter = QSplitter(Qt.Horizontal)  # type: ignore[attr-defined]
        splitter.addWidget(self._facet_panel)
        splitter.addWidget(self._result_view)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([260, 940])
        main_layout.addWidget(splitter, 1)

        # Barra de estado
        self._setup_status_bar()

        # Barra de menú
        self._setup_menu()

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

    def _setup_menu(self) -> None:
        """Configurar barra de menú."""
        menubar = self.menuBar()
        if menubar is None:
            return

        # Menú Configuración
        config_menu = menubar.addMenu("&Configuración")
        if config_menu is not None:
            connection_action = QAction("&Conexión...", self)
            connection_action.setShortcut(QKeySequence("Ctrl+Shift+C"))
            connection_action.triggered.connect(self._show_connection_dialog)
            config_menu.addAction(connection_action)

            preferences_action = QAction("&Preferencias...", self)
            preferences_action.setShortcut(QKeySequence("Ctrl+,"))
            preferences_action.triggered.connect(self._show_settings_dialog)
            config_menu.addAction(preferences_action)

            config_menu.addSeparator()

            exit_action = QAction("&Salir", self)
            exit_action.setShortcut(QKeySequence("Ctrl+Q"))
            exit_action.triggered.connect(self._close_app)
            config_menu.addAction(exit_action)

        # Menú Ayuda
        help_menu = menubar.addMenu("&Ayuda")
        if help_menu is not None:
            about_action = QAction("&Acerca de...", self)
            about_action.triggered.connect(self._show_about_dialog)
            help_menu.addAction(about_action)

    @staticmethod
    def _close_app() -> None:
        """Cerrar la aplicación."""
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def _setup_connections(self) -> None:
        """Conectar señales entre widgets."""
        self._search_bar.search_requested.connect(self._on_search)
        self._facet_panel.filter_changed.connect(self._on_filter_changed)
        self._result_view.product_activated.connect(self._on_product_activated)
        self._purchase_price_toggle.toggled.connect(
            self._on_purchase_price_visibility_changed
        )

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

            from consulta_productos.config.settings import settings

            self._result_view.set_visible_columns(list(settings.visible_columns))
            self._session_manager = SearchSessionManager(
                engine=engine,
                debounce_ms=settings.debounce_ms,
                max_workers=settings.search_workers,
            )
            self._session_manager.result_ready.connect(self._on_result_ready)
            self._session_manager.search_error.connect(self._on_search_error)
            self._session_id = self._session_manager.create_session()

            count = self._catalog.count
            self._count_label.setText(f"{count} productos")
            self._status_label.setText("Listo")
            logger.info("Catálogo cargado: %d productos", count)
            # Cargar el catálogo inicial y sus facetas aunque no exista texto.
            self._on_search("")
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
        self._session_manager.search(
            session_id=self._session_id,
            query=query,
            filters=self._facet_panel.current_filter(),
            sort=SortMode.RELEVANCE,
        )

    def _on_filter_changed(self, filters: FilterState) -> None:
        """Manejar cambio de filtros."""
        query = self._search_bar.text.strip()
        if self._session_manager is None or self._session_id is None:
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

    def _on_purchase_price_visibility_changed(self, visible: bool) -> None:
        """Revelar u ocultar el precio de compra de forma explícita."""
        self._result_view.set_purchase_price_visible(visible)
        self._purchase_price_toggle.setToolTip(
            "Ocultar la columna de precio de compra"
            if visible
            else "Mostrar temporalmente la columna de precio de compra"
        )

    def _on_product_activated(self, product: Product) -> None:
        """Manejar doble clic en producto — mostrar ProductDetailDialog."""
        logger.debug("Producto activado: %s - %s", product.code, product.name)
        dialog = ProductDetailDialog(product, parent=self)
        dialog.exec_()

    # --- Diálogos ---

    def _show_connection_dialog(self) -> None:
        """Mostrar diálogo de conexión."""
        from consulta_productos.config.settings import settings

        dialog = ConnectionDialog(settings.database, parent=self)
        dialog.connection_accepted.connect(self._on_connection_accepted)
        dialog.exec_()

    def _on_connection_accepted(self, config: DatabaseConfig) -> None:
        """Manejar conexión aceptada."""
        from consulta_productos.config.settings import settings

        settings.database = config
        settings.save()
        credential_saved = settings.remember_database_password()
        logger.info("Configuración de conexión actualizada")

        if config.remember_password and not credential_saved:
            QMessageBox.warning(
                self,
                "Conexión",
                "La configuración se guardó, pero no fue posible recordar la "
                "contraseña porque no hay un almacén seguro disponible.\n\n"
                "En Linux instale 'secret-tool' (paquete libsecret) o continúe "
                "usando la variable DB_PASSWORD.",
            )
            return

        password_message = (
            "La contraseña quedó guardada en el almacén seguro del sistema."
            if config.remember_password
            else "La contraseña guardada fue eliminada y solo se usará durante esta sesión."
        )
        QMessageBox.information(
            self,
            "Conexión",
            "Configuración de conexión guardada.\n"
            f"{password_message}\n"
            "Reinicie la aplicación para aplicar los cambios.",
        )

    def _show_settings_dialog(self) -> None:
        """Mostrar diálogo de preferencias."""
        from consulta_productos.config.settings import settings

        dialog = SettingsDialog(config=settings, parent=self)
        if dialog.exec_() == SettingsDialog.Accepted:
            applied = dialog.get_settings()
            if applied is not None:
                from consulta_productos.config.settings import settings as app_settings

                app_settings.max_search_results = applied.max_search_results
                app_settings.debounce_ms = applied.debounce_ms
                app_settings.search_workers = applied.search_workers
                app_settings.visible_columns = applied.visible_columns
                app_settings.save()
                self._result_view.set_visible_columns(list(applied.visible_columns))
                # La preferencia de columnas no revela automáticamente el precio de compra.
                self._result_view.set_purchase_price_visible(
                    self._purchase_price_toggle.isChecked()
                )
                logger.info("Configuración actualizada")

    def _show_about_dialog(self) -> None:
        """Mostrar diálogo Acerca de."""
        dialog = AboutDialog(parent=self)
        dialog.exec_()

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
