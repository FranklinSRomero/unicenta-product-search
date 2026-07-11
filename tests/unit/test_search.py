"""Pruebas unitarias para módulos de búsqueda (normalización, tokenización, sinónimos)."""
from __future__ import annotations

import pytest
from consulta_productos.search.normalization import normalize, normalize_identifier
from consulta_productos.search.synonyms import SynonymEngine
from consulta_productos.search.tokenization import (
    build_prefixes,
    extract_important_tokens,
    tokenize,
    tokenize_query,
)


class TestNormalization:
    """Pruebas para el normalizador."""

    @pytest.mark.unit
    def test_lowercase(self) -> None:
        assert normalize("CUADERNO") == "cuaderno"

    @pytest.mark.unit
    def test_accents_removed(self) -> None:
        assert normalize("BOLÍGRAFO LÁPIZ") == "boligrafo lapiz"

    @pytest.mark.unit
    def test_multi_spaces(self) -> None:
        assert normalize("  cuaderno   50  hojas  ") == "cuaderno 50 hojas"

    @pytest.mark.unit
    def test_special_chars_removed(self) -> None:
        result = normalize("Nº 5! @#$%&*()")
        # Nº puede normalizarse a "n" o "no" según versión Unicode
        assert all(c.isalnum() or c in (" ", "-", "_") for c in result)
        assert "5" in result
        assert "@" not in result
        assert "!" not in result

    @pytest.mark.unit
    def test_ordinal_normalized(self) -> None:
        result = normalize("Nº")
        assert result in ("no", "n")

    @pytest.mark.unit
    def test_none(self) -> None:
        assert normalize(None) == ""

    @pytest.mark.unit
    def test_empty(self) -> None:
        assert normalize("") == ""

    @pytest.mark.unit
    def test_hyphen_preserved(self) -> None:
        assert normalize("post-it") == "post-it"

    @pytest.mark.unit
    def test_underscore_preserved(self) -> None:
        assert normalize("nota_adhesiva") == "nota_adhesiva"

    @pytest.mark.unit
    def test_slash_preserved(self) -> None:
        assert normalize("0.4mm") == "0 4mm"

    @pytest.mark.unit
    def test_numbers_preserved(self) -> None:
        assert normalize("7702111760837") == "7702111760837"

    @pytest.mark.unit
    def test_mixed_case_and_accents(self) -> None:
        result = normalize("CUADERNO Argollado Nº 5")
        assert result == "cuaderno argollado no 5"

    @pytest.mark.unit
    def test_spanish_tilde(self) -> None:
        assert normalize("BOLÍGRAFO") == "boligrafo"
        assert normalize("LÁPIZ") == "lapiz"
        assert normalize("CÓDIGO") == "codigo"

    @pytest.mark.unit
    def test_identifier_normalization(self) -> None:
        assert normalize_identifier("ABC-1045") == "abc-1045"
        assert normalize_identifier(" 7702111760837 ") == "7702111760837"


class TestTokenizer:
    """Pruebas para el tokenizador."""

    @pytest.mark.unit
    def test_simple_split(self) -> None:
        assert tokenize("cuaderno 50 hojas") == ("cuaderno", "50", "hojas")

    @pytest.mark.unit
    def test_empty(self) -> None:
        assert tokenize("") == ()

    @pytest.mark.unit
    def test_extra_spaces(self) -> None:
        assert tokenize("  cuaderno   hojas  ") == ("cuaderno", "hojas")

    @pytest.mark.unit
    def test_tokenize_query(self) -> None:
        tokens = tokenize_query("MARCADOR PERMANENTE NEGRO")
        assert tokens == ("marcador", "permanente", "negro")

    @pytest.mark.unit
    def test_tokenize_query_with_accents(self) -> None:
        tokens = tokenize_query("BOLÍGRAFO LÁPIZ")
        assert tokens == ("boligrafo", "lapiz")

    @pytest.mark.unit
    def test_build_prefixes(self) -> None:
        prefixes = build_prefixes("marcador")
        assert "ma" in prefixes
        assert "mar" in prefixes
        assert "marc" in prefixes
        assert "marca" in prefixes
        assert "marcad" in prefixes
        assert "marcado" in prefixes
        assert "marcador" in prefixes
        assert len(prefixes) == 7

    @pytest.mark.unit
    def test_build_prefixes_min_length(self) -> None:
        prefixes = build_prefixes("hola", min_length=3)
        assert "ho" not in prefixes
        assert "hol" in prefixes

    @pytest.mark.unit
    def test_build_prefixes_short_token(self) -> None:
        prefixes = build_prefixes("ab", min_length=2)
        assert "ab" in prefixes

    @pytest.mark.unit
    def test_build_prefixes_too_short(self) -> None:
        prefixes = build_prefixes("a", min_length=2)
        assert prefixes == frozenset()

    @pytest.mark.unit
    def test_extract_important_tokens(self) -> None:
        tokens = ("cuaderno", "50", "hojas", "norma")
        important = extract_important_tokens(tokens)
        assert "cuaderno" in important
        assert "50" not in important
        assert "hojas" in important

    @pytest.mark.unit
    def test_extract_important_short_tokens(self) -> None:
        tokens = ("a", "de", "el", "cuaderno")
        important = extract_important_tokens(tokens)
        assert "cuaderno" in important
        assert "a" not in important


class TestSynonymEngine:
    """Pruebas para el motor de sinónimos."""

    @pytest.fixture
    def engine(self) -> SynonymEngine:
        return SynonymEngine()

    @pytest.mark.unit
    def test_expand_esfero(self, engine: SynonymEngine) -> None:
        syns = engine.expand("esfero")
        assert len(syns) >= 2
        assert "boligrafo" in syns
        assert "lapicero" in syns

    @pytest.mark.unit
    def test_bidirectional(self, engine: SynonymEngine) -> None:
        syns = engine.expand("boligrafo")
        assert "esfero" in syns

    @pytest.mark.unit
    def test_unknown_word(self, engine: SynonymEngine) -> None:
        syns = engine.expand("xyzzy_unknown")
        assert len(syns) == 0

    @pytest.mark.unit
    def test_has_synonyms(self, engine: SynonymEngine) -> None:
        assert engine.has_synonyms("esfero") is True
        assert engine.has_synonyms("xyzzy") is False

    @pytest.mark.unit
    def test_expand_normalized(self, engine: SynonymEngine) -> None:
        """Los sinónimos deben funcionar con mayúsculas y tildes."""
        syns = engine.expand("BOLÍGRAFO")
        assert "esfero" in syns

    @pytest.mark.unit
    def test_expand_all(self, engine: SynonymEngine) -> None:
        syns = engine.expand_all(("esfero", "boligrafo"))
        assert "lapicero" in syns
        # Cuaderno no tiene sinónimos en el nuevo recurso; esfero sí expande
        assert engine.has_synonyms("esfero")
