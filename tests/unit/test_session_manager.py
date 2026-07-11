"""Tests para search/session.py y search/session_manager.py."""
from __future__ import annotations

from datetime import datetime

import pytest
from consulta_productos.domain.search_query import (
    FilterState,
    SearchRequest,
    SearchResult,
    SortMode,
)
from consulta_productos.search.session import SearchSession
from consulta_productos.search.session_manager import SearchSessionManager


@pytest.fixture
def empty_catalog():
    """CatalogSnapshot vacío construido con CatalogBuilder."""
    from consulta_productos.domain.catalog import CatalogBuilder

    return CatalogBuilder(version=1).build()


@pytest.fixture
def engine_stub(mocker):
    """Stub de SearchEngine que devuelve resultados predecibles."""
    engine = mocker.MagicMock()
    engine.search.return_value = SearchResult(
        session_id="s0001",
        request_version=1,
        catalog_version=1,
        product_indices=(0,),
        total_count=1,
        facets=(),
        suggestions=(),
        elapsed_ms=5.0,
    )
    engine._catalog = mocker.MagicMock()
    engine._catalog.version = 1
    return engine


class TestCatalogFixtures:
    """Tests para fixtures de CatalogSnapshot."""

    def test_empty_catalog_uses_builder(self, empty_catalog):
        """empty_catalog debe construirse con CatalogBuilder, no manualmente."""
        from consulta_productos.domain.catalog import CatalogSnapshot

        assert isinstance(empty_catalog, CatalogSnapshot)
        assert empty_catalog.version == 1
        assert empty_catalog.count == 0
        assert empty_catalog.products == ()
        assert isinstance(empty_catalog.token_index, dict)
        # Verificar que token_index values son FrozenSet[int]
        for val in empty_catalog.token_index.values():
            assert isinstance(val, frozenset)

    def test_empty_catalog_has_all_indexes(self, empty_catalog):
        """empty_catalog debe tener todos los índices como dicts vacíos."""
        assert empty_catalog.token_index == {}
        assert empty_catalog.category_index == {}
        assert empty_catalog.supplier_index == {}
        assert empty_catalog.uom_index == {}
        assert empty_catalog.stock_index == {}
        assert empty_catalog.price_ranges == {}
        assert isinstance(empty_catalog.vocabulary, frozenset)
        assert empty_catalog.vocabulary == frozenset()

    def test_token_index_values_are_immutable(self, empty_catalog):
        """Los valores de token_index deben ser FrozenSet[int] (inmutables)."""
        for val in empty_catalog.token_index.values():
            assert isinstance(val, frozenset)

    def test_all_index_values_are_frozenset(self, sample_catalog):
        """Todos los índices deben tener valores FrozenSet[int]."""
        catalog = sample_catalog
        # Verificar todos los índices
        for name in ("token_index", "category_index", "supplier_index",
                      "uom_index", "stock_index", "price_ranges"):
            idx = getattr(catalog, name)
            assert isinstance(idx, dict)
            for val in idx.values():
                assert isinstance(val, frozenset), \
                    f"{name}.values() debe ser frozenset, got {type(val)}"
        assert isinstance(catalog.vocabulary, frozenset)

    def test_frozenset_prevents_mutation(self, sample_catalog):
        """Los frozensets en índices deben rechazar mutación."""
        catalog = sample_catalog
        for val in catalog.token_index.values():
            with pytest.raises(AttributeError):
                val.add(999)
            with pytest.raises(AttributeError):
                val.remove(0)
            with pytest.raises(AttributeError):
                val.discard(0)
            break  # Probar solo el primer valor


class TestSearchSession:
    """Tests para SearchSession."""

    def test_create_session(self):
        session = SearchSession(session_id="s001")
        assert session.session_id == "s001"
        assert isinstance(session.created_at, datetime)
        assert session.current_request is None
        assert session.current_result is None
        assert session.history == ()
        assert isinstance(session.filters, FilterState)
        assert session.sort_mode == SortMode.RELEVANCE

    def test_push_history(self, sample_request, sample_result):
        session = SearchSession(session_id="s001")
        session.push_history(sample_request, sample_result)
        assert len(session.history) == 1
        assert session.history[0] == (sample_request, sample_result)
        assert session.current_request == sample_request
        assert session.current_result == sample_result

    def test_push_history_limit(self, sample_request, sample_result):
        session = SearchSession(session_id="s001")
        for i in range(60):
            req = SearchRequest(
                session_id=sample_request.session_id,
                request_version=i,
                catalog_version=i,
                query=f"q{i}",
                filters=sample_request.filters,
                sort_mode=sample_request.sort_mode,
            )
            session.push_history(req, sample_result)
        assert len(session.history) == SearchSession.MAX_HISTORY  # 50
        assert session.history[0][0].query == "q10"  # primero tras truncar
        assert session.history[-1][0].query == "q59"  # último


class TestSearchSessionManager:
    """Tests para SearchSessionManager."""

    def test_create_session(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub)
        with qtbot.waitSignal(manager.session_created) as blocker:
            sid = manager.create_session()
        assert blocker.signal_triggered
        assert sid == "s0001"
        assert manager.get_session_count() == 1
        session = manager.get_session(sid)
        assert session is not None
        assert session.session_id == sid

    def test_create_multiple_sessions(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub, max_sessions=3)
        sids = []
        with qtbot.waitSignals([manager.session_created] * 3, timeout=500):
            for _ in range(3):
                sids.append(manager.create_session())
        assert len(sids) == 3
        assert manager.get_session_count() == 3

    def test_create_over_max_recycles_oldest(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub, max_sessions=2)
        s1 = manager.create_session()
        s2 = manager.create_session()
        signals = []
        manager.session_closed.connect(signals.append)
        s3 = manager.create_session()
        assert manager.get_session_count() == 2
        assert manager.get_session(s1) is None  # cerrada
        assert manager.get_session(s2) is not None
        assert manager.get_session(s3) is not None
        assert s1 in signals

    def test_close_session(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub)
        sid = manager.create_session()
        with qtbot.waitSignal(manager.session_closed) as blocker:
            manager.close_session(sid)
        assert blocker.signal_triggered
        assert manager.get_session(sid) is None
        assert manager.get_session_count() == 0

    def test_close_all(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub, max_sessions=5)
        for _ in range(3):
            manager.create_session()
        manager.close_all()
        assert manager.get_session_count() == 0

    def test_search_rejects_unknown_session(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub)
        manager.search(session_id="noexiste", query="test")

    def test_search_emits_result_after_debounce(self, qtbot, engine_stub):
        """Búsqueda completa: search() -> debounce -> QThreadPool -> result_ready."""
        manager = SearchSessionManager(engine=engine_stub, debounce_ms=50)
        sid = manager.create_session()

        with qtbot.waitSignal(manager.result_ready, timeout=2000) as blocker:
            manager.search(session_id=sid, query="boligrafo")

        assert blocker.signal_triggered
        session_id, result = blocker.args
        assert session_id == sid
        assert result.total_count == 1

    def test_debounce_cancels_previous(self, qtbot, engine_stub):
        """Dos search() rápidos: solo el último debe ejecutarse."""
        manager = SearchSessionManager(engine=engine_stub, debounce_ms=100)
        sid = manager.create_session()

        results = []
        manager.result_ready.connect(lambda sid, r: results.append((sid, r)))

        manager.search(session_id=sid, query="primero")
        manager.search(session_id=sid, query="segundo")

        qtbot.wait(500)

        assert len(results) == 1
        assert results[0][1].total_count == 1

    def test_search_updates_filters(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub, debounce_ms=50)
        sid = manager.create_session()
        filters = FilterState(categories=frozenset({"1", "2"}))

        with qtbot.waitSignal(manager.result_ready, timeout=2000):
            manager.search(session_id=sid, query="test", filters=filters)

        session = manager.get_session(sid)
        assert session is not None
        assert session.filters.categories == frozenset({"1", "2"})
        assert session.current_request is not None
        assert session.current_request.filters.categories == frozenset({"1", "2"})

    def test_cancel_pending(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub, debounce_ms=200)
        sid = manager.create_session()

        results = []
        manager.result_ready.connect(lambda sid, r: results.append((sid, r)))

        manager.search(session_id=sid, query="test")
        manager.cancel_pending(sid)

        qtbot.wait(500)
        assert len(results) == 0

    def test_error_signal(self, qtbot, mocker):
        """Cuando engine.search() falla, debe emitir search_error."""
        engine = mocker.MagicMock()
        engine.search.side_effect = ValueError("DB caída")
        engine._catalog = mocker.MagicMock()
        engine._catalog.version = 1

        manager = SearchSessionManager(engine=engine, debounce_ms=50)
        sid = manager.create_session()

        with qtbot.waitSignal(manager.search_error, timeout=2000) as blocker:
            manager.search(session_id=sid, query="fallo")

        assert blocker.signal_triggered
        session_id, error_msg = blocker.args
        assert session_id == sid
        assert "DB caída" in error_msg

    def test_push_history_on_result(self, qtbot, engine_stub):
        manager = SearchSessionManager(engine=engine_stub, debounce_ms=50)
        sid = manager.create_session()

        with qtbot.waitSignal(manager.result_ready, timeout=2000):
            manager.search(session_id=sid, query="algo")

        session = manager.get_session(sid)
        assert session is not None
        assert len(session.history) == 1

    def test_search_different_sessions_independent(self, qtbot, engine_stub):
        """Búsquedas en sesiones distintas no interfieren."""
        manager = SearchSessionManager(engine=engine_stub, debounce_ms=50)
        s1 = manager.create_session()
        s2 = manager.create_session()

        results = []
        manager.result_ready.connect(lambda sid, r: results.append(sid))

        with qtbot.waitSignals([manager.result_ready] * 2, timeout=3000):
            manager.search(session_id=s1, query="q1")
            manager.search(session_id=s2, query="q2")

        assert len(results) == 2
        assert s1 in results
        assert s2 in results

    def test_max_workers_respected(self, engine_stub):
        manager = SearchSessionManager(engine=engine_stub, max_workers=2)
        assert manager._pool.maxThreadCount() == 2

    def test_default_max_workers(self, engine_stub):
        manager = SearchSessionManager(engine=engine_stub)
        assert manager._pool.maxThreadCount() == 2

    def test_close_session_cancels_pending(self, qtbot, engine_stub):
        """Cerrar sesión con búsqueda pendiente no debe emitir resultado."""
        manager = SearchSessionManager(engine=engine_stub, debounce_ms=200)
        sid = manager.create_session()

        results = []
        manager.result_ready.connect(lambda sid, r: results.append(sid))

        manager.search(session_id=sid, query="perdida")
        manager.close_session(sid)

        qtbot.wait(500)
        assert len(results) == 0
        assert manager.get_session(sid) is None


@pytest.fixture
def sample_request():
    return SearchRequest(
        session_id="s001",
        request_version=1,
        catalog_version=1,
        query="boligrafo",
        filters=FilterState(),
        sort_mode=SortMode.RELEVANCE,
    )


@pytest.fixture
def sample_result():
    return SearchResult(
        session_id="s001",
        request_version=1,
        catalog_version=1,
        product_indices=(),
        total_count=0,
        facets=(),
        suggestions=(),
        elapsed_ms=0.0,
    )
