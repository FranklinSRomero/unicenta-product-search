"""Motor de búsqueda de productos con pipeline completo."""
from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import replace
from typing import Dict, FrozenSet, List, Optional, Sequence, Set, Tuple

from consulta_productos.domain.catalog import CatalogSnapshot
from consulta_productos.domain.product import Product
from consulta_productos.domain.search_query import (
    Facet,
    FacetValue,
    FilterState,
    PriceField,
    PriceFilter,
    PriceOperator,
    PriceRange,
    SearchRequest,
    SearchResult,
    SortMode,
    StockState,
)
from consulta_productos.search.abbrev import AbbreviationExpander
from consulta_productos.search.protector import ProtectedPatternMatcher
from consulta_productos.search.ranking import RankingPolicy
from consulta_productos.search.spelling import SpellingAliasEngine
from consulta_productos.search.stopwords import StopwordFilter
from consulta_productos.search.synonyms import SynonymEngine
from consulta_productos.search.tokenization import extract_important_tokens, tokenize_query
from consulta_productos.search.use_cases import UseCaseEngine

_MIN_LITERAL_RESULTS = 10


class SearchEngine:
    """Motor de búsqueda con pipeline completo.

    Pipeline:
    1. Detectar código/referencia
    2. Proteger identificadores
    3. Normalizar
    4. Aplicar aliases ortográficos (solo tokens no protegidos)
    5. Expandir abreviaturas (solo tokens no protegidos)
    6. Matcheo exacto y por prefijo
    7. Sinónimos (menor peso)
    8. Casos de uso (fallback si pocos resultados)
    9. Ranking según política
    """

    def __init__(
        self,
        catalog: CatalogSnapshot,
        synonyms: SynonymEngine,
        spelling: Optional[SpellingAliasEngine] = None,
        abbrev: Optional[AbbreviationExpander] = None,
        stopwords: Optional[StopwordFilter] = None,
        use_cases: Optional[UseCaseEngine] = None,
        ranking: Optional[RankingPolicy] = None,
        protector: Optional[ProtectedPatternMatcher] = None,
    ) -> None:
        self._catalog = catalog
        self._synonyms = synonyms

        # Inicializar engines con defaults si no se proporcionan
        self._spelling = spelling or SpellingAliasEngine()
        self._abbrev = abbrev or AbbreviationExpander()
        self._stopwords = stopwords or StopwordFilter()
        self._use_cases = use_cases or UseCaseEngine()
        self._ranking = ranking or RankingPolicy()
        self._protector = protector or ProtectedPatternMatcher()

    def search(self, request: SearchRequest) -> SearchResult:
        """Ejecutar búsqueda con pipeline completo."""
        t0 = time.perf_counter()

        if request.catalog_version != self._catalog.version:
            return self._empty_result(request, -1.0)

        if not request.query.strip():
            return self._all_with_filters(request, t0)

        # Pipeline. Los códigos de producto pueden ser numéricos y cortos
        # (por ejemplo, "381" o "0542"), no solamente EAN de 8-14 dígitos.
        normalized_query = request.query.strip()
        is_identifier = (
            self._protector.is_code_or_ref_query(request.query)
            or normalized_query.isdigit()
        )
        use_case_tokens: Tuple[str, ...] = ()

        # 1-2: Normalizar y tokenizar
        raw_tokens = tokenize_query(request.query)

        if not raw_tokens:
            return self._all_with_filters(request, t0)

        # 3: Proteger identificadores
        protected = self._protector.protect_tokens(raw_tokens)

        # 4: Aliases ortográficos (solo tokens no protegidos)
        corrected_tokens = self._spelling.correct_all(raw_tokens, protected)

        # 5: Abreviaturas (solo tokens no protegidos)
        expanded_tokens = self._abbrev.expand_all(corrected_tokens, protected)

        # 5b: Stopwords
        filtered_tokens = self._stopwords.filter_tokens(
            expanded_tokens, is_identifier_query=is_identifier
        )
        important_tokens = extract_important_tokens(
            filtered_tokens,
            min_length=1 if is_identifier else 2,
            keep_numeric=is_identifier,
        )

        if not important_tokens:
            elapsed = (time.perf_counter() - t0) * 1000
            return self._empty_result(request, elapsed)

        # 6: Matcheo
        matched_indices = self._match_tokens(important_tokens, is_identifier)
        if not matched_indices:
            # 8: Fallback a casos de uso
            use_case_tokens = self._use_cases.expand(request.query)
            if use_case_tokens:
                matched_indices = self._match_tokens(use_case_tokens, is_identifier, require_all=False)

        if not matched_indices:
            elapsed = (time.perf_counter() - t0) * 1000
            return self._empty_result(request, elapsed)

        # 7: Scoring
        scored = self._score_products(
            matched_indices,
            important_tokens,
            use_case_tokens,
        )

        # 8: Si pocos resultados literales, intentar casos de uso
        if len(scored) < _MIN_LITERAL_RESULTS and not use_case_tokens:
            uc_tokens = self._use_cases.expand(request.query)
            if uc_tokens:
                uc_indices = self._match_tokens(uc_tokens, is_identifier, require_all=False)
                if uc_indices:
                    for idx in uc_indices:
                        if idx not in scored:
                            scored[idx] = self._ranking.use_case_expansion

        # 3. Filtrar
        filtered_indices = self._apply_filters(scored, request.filters)

        # 4. Ordenar
        sorted_indices = self._sort_results(filtered_indices, request.sort_mode)

        # 5. Paginar
        total_count = len(sorted_indices)
        page = sorted_indices[: request.max_results]

        # 6. Facetas
        facets = self._build_facets(tuple(scored.keys()), request.filters)

        elapsed = (time.perf_counter() - t0) * 1000

        return SearchResult(
            session_id=request.session_id,
            request_version=request.request_version,
            catalog_version=request.catalog_version,
            product_indices=tuple(page),
            total_count=total_count,
            facets=facets,
            suggestions=(),
            elapsed_ms=elapsed,
        )

    def _match_tokens(self, tokens: Tuple[str, ...], is_identifier: bool = False, require_all: bool = True) -> Set[int]:
        """Encontrar productos que coincidan con tokens.

        require_all=True: AND semántico (todos los tokens deben coincidir).
        require_all=False: OR semántico (cualquier token puede coincidir).
        """

        def _match_one(token: str) -> Set[int]:
            # Para códigos y referencias, una coincidencia exacta debe prevalecer
            # sobre los prefijos. Así, buscar "381" no incluye "3812".
            if is_identifier:
                exact_identifiers: Set[int] = set()
                code_index = self._catalog.products_by_code.get(token)
                reference_index = self._catalog.products_by_reference.get(token)
                if code_index is not None:
                    exact_identifiers.add(code_index)
                if reference_index is not None:
                    exact_identifiers.add(reference_index)
                if exact_identifiers:
                    return exact_identifiers

            # Coincidencia exacta en el índice textual
            exact: Set[int] = set(self._catalog.token_index.get(token, frozenset()))

            # Coincidencia por prefijo
            prefixes: Set[int] = set()
            for indexed_token, indices in self._catalog.token_index.items():
                if indexed_token.startswith(token) and indexed_token != token:
                    prefixes.update(indices)

            result = exact | prefixes

            # Sinónimos siempre (son equivalencias curadas, no fuzzy)
            if not is_identifier:
                syns = self._synonyms.expand(token)
                for syn in syns:
                    result.update(self._catalog.token_index.get(syn, frozenset()))

            return result

        sets: List[Set[int]] = [_match_one(t) for t in tokens]
        if not sets:
            return set()

        if require_all:
            result: Set[int] = sets[0]
            for s in sets[1:]:
                result &= s
            return result

        # OR semántico
        combined: Set[int] = set()
        for s in sets:
            combined |= s
        return combined

    def _score_products(
        self, indices: Set[int], tokens: Tuple[str, ...], use_case_terms: Tuple[str, ...] = ()
    ) -> Dict[int, float]:
        """Calcular puntuación usando RankingPolicy."""
        catalog = self._catalog
        scores: Dict[int, float] = defaultdict(float)
        r = self._ranking

        for idx in indices:
            product = catalog.products[idx]
            score = 0.0
            name_tokens_set = set(product.name_tokens)
            search_tokens_set = set(product.search_tokens)

            for token in tokens:
                # Coincidencia exacta en código
                if product.code and token == product.code.lower():
                    score += r.code_exact
                    continue
                # Coincidencia exacta en referencia
                if product.reference and token == product.reference.lower():
                    score += r.reference_exact
                    continue
                # Prefijo de código
                if product.code and product.code.lower().startswith(token):
                    score += r.code_prefix
                    continue
                # Prefijo de referencia
                if product.reference and product.reference.lower().startswith(token):
                    score += r.reference_prefix
                    continue
                # Token exacto en search_tokens
                if token in search_tokens_set:
                    score += r.name_exact
                # Prefijo en search_tokens
                elif any(st.startswith(token) for st in search_tokens_set):
                    score += r.name_prefix

                # Token exacto en nombre
                if token in name_tokens_set:
                    score += r.name_and_category * 0.5

                # Categoría coincidente
                cat_tokens = tokenize_query(product.category_name)
                if token in cat_tokens:
                    score += r.name_and_category * 0.3

                # Proveedor coincidente
                sup_tokens = tokenize_query(product.supplier_name)
                if token in sup_tokens:
                    score += r.name_and_supplier * 0.3

            # Sinónimos (menor peso que literal)
            syns_expanded = self._synonyms.expand_all(tokens)
            for syn in syns_expanded:
                if syn in search_tokens_set:
                    score += r.literal_synonym
                    break

            # Casos de uso (peso menor que sinónimos)
            if use_case_terms:
                for term in use_case_terms:
                    if term in search_tokens_set or term in name_tokens_set:
                        score += r.use_case_expansion
                        break

            # Penalización por términos faltantes
            missing = len(tokens) - sum(
                1 for t in tokens
                if t in search_tokens_set or any(st.startswith(t) for st in search_tokens_set)
            )
            score += missing * r.penalty("missing_query_term")

            scores[idx] = score

        return scores

    def _apply_filters(
        self, scored: Dict[int, float], filters: FilterState
    ) -> Dict[int, float]:
        """Aplicar filtros y devolver solo productos que pasan."""
        if filters.is_empty():
            return scored
        catalog = self._catalog
        result: Dict[int, float] = {}
        for idx, score in scored.items():
            if self._passes_filter(catalog.products[idx], filters):
                result[idx] = score
        return result

    def _passes_filter(self, product: Product, filters: FilterState) -> bool:
        if filters.categories and product.category_id not in filters.categories:
            return False
        if filters.suppliers and (not product.supplier_id or product.supplier_id not in filters.suppliers):
            return False
        if filters.stock_states:
            ps = product.stock_state
            mapped = {
                StockState.POSITIVE: "POSITIVO",
                StockState.ZERO: "CERO",
                StockState.NEGATIVE: "NEGATIVO",
            }
            if not any(mapped[s] == ps for s in filters.stock_states):
                return False
        if filters.price_range and not self._passes_price_range(product, filters.price_range):
            return False
        if filters.price_filter and not self._passes_price_filter(product, filters.price_filter):
            return False
        if filters.uoms and (not product.uom_id or product.uom_id not in filters.uoms):
            return False
        if filters.product_types and product.product_type_label not in filters.product_types:
            return False
        return True

    def _passes_price_range(self, product: Product, pr: PriceRange) -> bool:
        """Compatibilidad con los rangos de precio heredados."""
        price = product.price_sell
        if pr.min_price is not None and price < pr.min_price:
            return False
        if pr.max_price is not None and price > pr.max_price:
            return False
        return True

    @staticmethod
    def _passes_price_filter(product: Product, price_filter: PriceFilter) -> bool:
        """Aplicar una comparación monetaria sobre compra o venta."""
        price = (
            product.price_buy
            if price_filter.field == PriceField.BUY
            else product.price_sell
        )
        value = price_filter.value
        operator = price_filter.operator

        if operator == PriceOperator.LESS_THAN:
            return price < value
        if operator == PriceOperator.LESS_THAN_OR_EQUAL:
            return price <= value
        if operator == PriceOperator.EQUAL:
            return price == value
        if operator == PriceOperator.GREATER_THAN_OR_EQUAL:
            return price >= value
        if operator == PriceOperator.GREATER_THAN:
            return price > value

    def _sort_results(self, scored: Dict[int, float], sort: SortMode) -> Sequence[int]:
        catalog = self._catalog
        if sort == SortMode.RELEVANCE:
            return sorted(scored, key=lambda i: (-scored[i], catalog.products[i].name.lower()))
        items = list(scored.keys())
        if sort == SortMode.NAME:
            items.sort(key=lambda i: catalog.products[i].name.lower())
        elif sort == SortMode.CODE:
            items.sort(key=lambda i: (catalog.products[i].code.lower() if catalog.products[i].code else "",))
        elif sort == SortMode.PRICE_ASC:
            items.sort(key=lambda i: float(catalog.products[i].price_sell))
        elif sort == SortMode.PRICE_DESC:
            items.sort(key=lambda i: -float(catalog.products[i].price_sell))
        elif sort == SortMode.STOCK_ASC:
            items.sort(key=lambda i: float(catalog.products[i].stock_total))
        elif sort == SortMode.STOCK_DESC:
            items.sort(key=lambda i: -float(catalog.products[i].stock_total))
        return items

    def _build_facets(
        self,
        candidate_indices: Sequence[int],
        active_filters: FilterState,
    ) -> Tuple[Facet, ...]:
        """Construir facetas sin colapsar el grupo que se está filtrando.

        Cada grupo se calcula aplicando todos los filtros salvo el suyo. Esto
        mantiene disponibles los demás valores de una faceta multiselección y
        permite retirar filtros que actualmente producen cero resultados.
        """
        catalog = self._catalog

        def products_for(filters: FilterState) -> List[Product]:
            return [
                catalog.products[idx]
                for idx in candidate_indices
                if self._passes_filter(catalog.products[idx], filters)
            ]

        def values_for(
            counts: Dict[str, int],
            labels: Dict[str, str],
            selected: FrozenSet[str],
        ) -> Tuple[FacetValue, ...]:
            keys = set(counts) | set(selected)
            ordered = sorted(
                keys,
                key=lambda key: (
                    -counts.get(key, 0),
                    labels.get(key, key).casefold(),
                ),
            )
            return tuple(
                FacetValue(
                    key=key,
                    label=labels.get(key, key),
                    count=counts.get(key, 0),
                    selected=key in selected,
                )
                for key in ordered
            )

        facets: List[Facet] = []

        category_products = products_for(
            replace(active_filters, categories=frozenset())
        )
        categories: Dict[str, int] = defaultdict(int)
        category_labels: Dict[str, str] = {}
        for product in category_products:
            categories[product.category_id] += 1
            category_labels[product.category_id] = product.category_name
        if len(categories) > 1 or bool(active_filters.categories):
            facets.append(
                Facet(
                    id="category",
                    label="Categoria",
                    values=values_for(
                        categories,
                        category_labels,
                        active_filters.categories,
                    ),
                )
            )

        supplier_products = products_for(
            replace(active_filters, suppliers=frozenset())
        )
        suppliers: Dict[str, int] = defaultdict(int)
        supplier_labels: Dict[str, str] = {}
        for product in supplier_products:
            if product.supplier_id:
                suppliers[product.supplier_id] += 1
                supplier_labels[product.supplier_id] = product.supplier_name
        if len(suppliers) > 1 or bool(active_filters.suppliers):
            facets.append(
                Facet(
                    id="supplier",
                    label="Proveedor",
                    values=values_for(
                        suppliers,
                        supplier_labels,
                        active_filters.suppliers,
                    ),
                )
            )

        stock_products = products_for(
            replace(active_filters, stock_states=frozenset())
        )
        stock_keys = {
            "POSITIVO": StockState.POSITIVE.value,
            "CERO": StockState.ZERO.value,
            "NEGATIVO": StockState.NEGATIVE.value,
        }
        stock_labels = {
            StockState.POSITIVE.value: "Stock positivo",
            StockState.ZERO.value: "Sin stock",
            StockState.NEGATIVE.value: "Stock negativo",
        }
        stock_counts: Dict[str, int] = defaultdict(int)
        for product in stock_products:
            stock_counts[stock_keys[product.stock_state]] += 1
        selected_stock = frozenset(state.value for state in active_filters.stock_states)
        if stock_counts or selected_stock:
            facets.append(
                Facet(
                    id="stock_state",
                    label="Stock",
                    values=values_for(stock_counts, stock_labels, selected_stock),
                )
            )

        uom_products = products_for(replace(active_filters, uoms=frozenset()))
        uoms: Dict[str, int] = defaultdict(int)
        uom_labels: Dict[str, str] = {}
        for product in uom_products:
            if product.uom_id:
                uoms[product.uom_id] += 1
                uom_labels[product.uom_id] = product.uom_name
        if len(uoms) > 1 or bool(active_filters.uoms):
            facets.append(
                Facet(
                    id="uom",
                    label="Unidad",
                    values=values_for(uoms, uom_labels, active_filters.uoms),
                )
            )

        type_products = products_for(
            replace(active_filters, product_types=frozenset())
        )
        product_types: Dict[str, int] = defaultdict(int)
        for product in type_products:
            product_types[product.product_type_label] += 1
        type_labels = {key: key for key in product_types}
        if len(product_types) > 1 or bool(active_filters.product_types):
            facets.append(
                Facet(
                    id="product_type",
                    label="Tipo",
                    values=values_for(
                        product_types,
                        type_labels,
                        active_filters.product_types,
                    ),
                    multi_select=False,
                )
            )

        return tuple(facets)

    def _all_with_filters(self, request: SearchRequest, t0: float) -> SearchResult:
        catalog = self._catalog
        all_indices = set(range(catalog.count))
        scored = {i: 0.0 for i in all_indices}
        filtered = self._apply_filters(scored, request.filters)
        sorted_indices = self._sort_results(filtered, request.sort_mode)
        total_count = len(sorted_indices)
        page = sorted_indices[: request.max_results]
        facets = self._build_facets(tuple(all_indices), request.filters)
        elapsed = (time.perf_counter() - t0) * 1000
        return SearchResult(
            session_id=request.session_id,
            request_version=request.request_version,
            catalog_version=request.catalog_version,
            product_indices=tuple(page),
            total_count=total_count,
            facets=facets,
            suggestions=(),
            elapsed_ms=elapsed,
        )

    def _empty_result(self, request: SearchRequest, elapsed: float) -> SearchResult:
        return SearchResult(
            session_id=request.session_id,
            request_version=request.request_version,
            catalog_version=request.catalog_version,
            product_indices=(),
            total_count=0,
            facets=(),
            suggestions=(),
            elapsed_ms=elapsed if elapsed >= 0 else 0.0,
        )
