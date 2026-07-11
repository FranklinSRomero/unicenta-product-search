# Search Ranking — ConsultaProductos

## Overview

Search results are ranked by a **weighted scoring formula**. Each matching strategy (exact code match, partial name match, synonym expansion, etc.) contributes a configurable weight. Products with higher total scores appear first.

Weights are defined in [`resources/ranking_policy.json`](../resources/ranking_policy.json) and loaded at runtime by [`RankingPolicy`](../src/consulta_productos/search/ranking.py).

## Scoring Formula

For each product matched by the query, the final score is:

```
score = Σ(match_weight × match_count) + Σ(use_case_weight) + Σ(synonym_weight) + Σ(penalty)
```

### Match Contributions

Each query token is evaluated against each matched product sequentially. The **first** matching strategy wins for that token (early exit pattern in `SearchEngine._score_products()`):

| Priority | Strategy | Default Weight | Condition |
|----------|----------|----------------|-----------|
| 1 | `code_exact` | 1000 | Token equals product code (case-insensitive) |
| 2 | `reference_exact` | 950 | Token equals product reference |
| 3 | `code_prefix` | 880 | Token is a prefix of product code |
| 4 | `reference_prefix` | 850 | Token is a prefix of product reference |
| 5 | `name_exact` | 800 | Token found in product's `search_tokens` |
| 6 | `name_prefix` | 750 | Token is a prefix of any `search_token` |
| 7 | — | 700 | Token found in name_tokens (additive) |
| 8 | — | 500 × 0.3 | Token matches category name |
| 9 | — | 450 × 0.3 | Token matches supplier name |

### Synonym & Use-Case Contributions

After per-token scoring, additional contributions are applied **once per product**:

| Contribution | Weight | Condition |
|-------------|--------|-----------|
| `literal_synonym` | 350 | Any synonym of any query token found in product's search tokens |
| `use_case_expansion` | 300 | Use-case expanded terms match the product (fallback only) |

### Penalties

| Penalty | Value | Condition |
|---------|-------|-----------|
| `missing_query_term` | −120 × N | Per query token NOT found in the product's search tokens |

## Weight Reference

Complete list of all weights in [`ranking_policy.json`](../resources/ranking_policy.json):

```json
{
  "code_exact": 1000,
  "reference_exact": 950,
  "code_prefix": 880,
  "reference_prefix": 850,
  "name_exact": 800,
  "name_prefix": 750,
  "full_phrase_in_name": 700,
  "all_terms_in_name": 600,
  "name_and_category": 500,
  "name_and_supplier": 450,
  "literal_synonym": 350,
  "use_case_expansion": 300,
  "fuzzy_match_min": 200,
  "fuzzy_match_max": 299,
  "penalties": {
    "missing_query_term": -120,
    "fuzzy_edit": -35,
    "only_description_match": -80
  }
}
```

> **Note**: `fuzzy_match_min`, `fuzzy_match_max`, `fuzzy_edit`, and `only_description_match` are reserved for future fuzzy-matching integration via `rapidfuzz`. Currently, the search engine does not apply fuzzy fallback — this is a planned enhancement (see [engine.py](../src/consulta_productos/search/engine.py) `_match_tokens`).

## How Weights Are Applied

The scoring logic lives in `SearchEngine._score_products()` ([engine.py lines 209–284](../src/consulta_productos/search/engine.py)).

For each matched product and each query token:

1. **Check exact matches** (code, reference) — highest weights, short-circuit
2. **Check prefix matches** (code, reference) — next tier
3. **Check token presence** in `search_tokens` and `name_tokens`
4. **Check category/supplier matches** — lower additive bonuses
5. **Add synonym bonuses** once per product
6. **Add use-case expansion bonuses** once per product
7. **Apply missing-term penalty** (−120 × number of unmatched tokens)

### Example Scoring

**Query**: `"widget blue"`

| Product | Code Match | Name Match | Category | Synonyms | Missing | Total Score |
|---------|-----------|------------|----------|----------|---------|-------------|
| WIDGET-001 (blue widget) | code_exact: 1000 | name_exact: 800 | — | — | — | **1800** |
| WIDGET-002 (red widget) | code_prefix: 880 | name_exact: 800 | — | — | missing "blue": −120 | **1560** |
| GADGET-001 (gadget) | — | — | — | "widget" synonym: 350 | missing ×2: −240 | **110** |

## Tuning Guide

### When to adjust weights

| Symptom | Adjust |
|---------|--------|
| Code searches return too many unrelated results | Increase `code_exact` / `code_prefix` gap vs `name_exact` |
| Exact name matches buried under partial matches | Increase `name_exact` |
| Synonym matches overhwhelming literal matches | Decrease `literal_synonym` |
| Products with many matching terms still rank low | Decrease `missing_query_term` penalty magnitude |
| Category/supplier filters not discriminating enough | Increase `name_and_category` / `name_and_supplier` |

### How to tune

1. Open `resources/ranking_policy.json`
2. Adjust the relevant weight value
3. Restart the application (weights are loaded at startup)
4. Search and observe the new ranking order
5. Repeat

```bash
# Quick edit + restart loop
vim resources/ranking_policy.json
uv run python -m consulta_productos
```

### Before/After Example

**Scenario**: Users searching by product code (e.g., "PRD-042") were getting name matches ranked higher than exact code matches.

**Before** (`code_exact: 800`, `name_exact: 800` — equal weight):

| Match Type | Score | Rank |
|-----------|-------|------|
| Name contains "prd" | 800 | #1 |
| Exact code "PRD-042" | 800 | #2 |

**After** (`code_exact: 1000`, `name_exact: 800`):

| Match Type | Score | Rank |
|-----------|-------|------|
| Exact code "PRD-042" | 1000 | #1 |
| Name contains "prd" | 800 | #2 |

## Pipeline Integration

Ranking is the **scoring step** in the search pipeline ([engine.py](../src/consulta_productos/search/engine.py)):

```
Tokenize → Protect → Correct → Expand → Filter → MATCH → SCORE → Filter → Sort
                                                          ↑
                                                   RankingPolicy
                                                   (weights from JSON)
```

1. `_match_tokens()` finds candidate products (exact, prefix, synonym)
2. `_score_products()` assigns scores using `RankingPolicy`
3. If few literal results (< 10), `UseCaseEngine` fallback fires with lower weights
4. `_apply_filters()` removes non-matching facet selections
5. `_sort_results()` orders by score descending (or selected `SortMode`)

## Related Resources

| File | Purpose |
|------|---------|
| [`resources/ranking_policy.json`](../resources/ranking_policy.json) | Weight definitions |
| [`src/consulta_productos/search/ranking.py`](../src/consulta_productos/search/ranking.py) | `RankingPolicy` class — loads and exposes weights |
| [`src/consulta_productos/search/engine.py`](../src/consulta_productos/search/engine.py) | `SearchEngine._score_products()` — scoring implementation |
| [`src/consulta_productos/search/synonyms.py`](../src/consulta_productos/search/synonyms.py) | `SynonymEngine` — synonym resolution |
| [`src/consulta_productos/search/use_cases.py`](../src/consulta_productos/search/use_cases.py) | `UseCaseEngine` — intent-based expansion |
| [`resources/synonyms.json`](../resources/synonyms.json) | Business synonym definitions |
| [`resources/use_cases.json`](../resources/use_cases.json) | Use-case expansion rules |
| [`docs/architecture.md`](architecture.md) | Full pipeline description |

---

*Last updated: 2026-07-11 · Version 0.1.0*
