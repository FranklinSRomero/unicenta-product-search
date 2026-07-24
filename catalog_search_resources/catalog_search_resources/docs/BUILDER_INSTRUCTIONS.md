# Contrato de integración para el builder

Este paquete fue generado a partir de **7,344 nombres de producto**.

## Fuente de verdad

- MariaDB sigue siendo la fuente oficial durante la ejecución.
- `corpus/product_names.jsonl` es un corpus de desarrollo y pruebas.
- Nunca deduzca que dos filas son el mismo producto porque sus nombres coincidan.
- Código y referencia tienen prioridad sobre el nombre.

## Orden obligatorio del pipeline

1. Recibir la consulta original.
2. Detectar si parece código o referencia.
3. Proteger identificadores mediante `protected_patterns.json`.
4. Normalizar Unicode, tildes, mayúsculas y espacios.
5. Aplicar `spelling_aliases.json` solamente a tokens no protegidos.
6. Expandir abreviaturas seguras.
7. Buscar coincidencias exactas y por prefijo.
8. Aplicar sinónimos con menor peso que las coincidencias literales.
9. Aplicar `use_cases.json` solamente como señal secundaria o fallback.
10. Aplicar fuzzy únicamente si los pasos anteriores no ofrecen suficientes resultados.
11. Ordenar mediante `ranking_policy.json`.
12. Conservar razones de ranking para diagnóstico.

## Archivos productivos

- `resources/synonyms.json`
- `resources/spelling_aliases.json`
- `resources/abbreviations.json`
- `resources/stopwords.json`
- `resources/brands.json`
- `resources/colors.json`
- `resources/presentations.json`
- `resources/product_families.json`
- `resources/use_cases.json`
- `resources/protected_patterns.json`
- `resources/ranking_policy.json`

## Archivo no productivo

`resources/vocabulary_candidates.json` contiene propuestas automáticas y **no debe cargarse en producción** sin revisión y aprobación.

## Reglas críticas

- No corregir códigos, referencias, EAN, medidas o marcas protegidas.
- No reemplazar silenciosamente la consulta del usuario.
- No dar a una expansión semántica más puntuación que a una coincidencia literal.
- No tratar marcas, colores, presentaciones o tamaños como sinónimos.
- No usar similitud ortográfica para inferir relaciones de uso.
- Mantener los recursos recargables sin recompilar la aplicación.
- Registrar qué regla produjo cada expansión.
- Permitir desactivar una regla individual.

## Validación

Ejecutar los casos de `tests/search_test_cases.json`.

Criterio mínimo:

- Código o referencia exacta: rango 1.
- Nombre exacto: rango 1.
- Alias ortográfico aprobado: producto esperado dentro de los primeros 10.
- Sinónimo: producto esperado dentro de los primeros 10.
- Consulta por uso: producto esperado dentro de los primeros 15.
- Ninguna coincidencia fuzzy debe superar una coincidencia literal exacta.
