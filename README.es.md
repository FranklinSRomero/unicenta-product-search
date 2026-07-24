# ConsultaProductos

[English](README.md) | [Español](README.es.md)

Aplicación de escritorio para buscar productos y navegar catálogos MariaDB/MySQL. Está construida con **Python 3.8** y **PyQt5 5.15.10**.

Busca catálogos grandes con coincidencia aproximada, filtros por facetas, corrección ortográfica, expansión de abreviaturas y ranking con sinónimos, todo desde una interfaz de escritorio responsiva.

## Inicio rápido

### Requisitos

- **Python 3.8.x**; se recomienda 3.8.10 para Windows 7.
- **uv** >= 0.1.0; gestor de paquetes de Python.
- Una instancia MariaDB o MySQL con el catálogo de productos; la aplicación usa consultas de solo lectura.

### Instalación

```bash
git clone https://github.com/FranklinSRomero/unicenta-product-search.git
cd unicenta-product-search

# Crea el entorno e instala las dependencias bloqueadas.
uv sync --locked

# Opcional: configura una conexión por variables de entorno.
cp .env.example .env
```

No es obligatorio crear `.env`: también se puede configurar la conexión desde la aplicación. Las variables `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` y `LOCATION_ID` tienen prioridad sobre la configuración guardada.

### Ejecutar

```bash
uv run python -m consulta_productos
```

La aplicación carga el catálogo al iniciar. En catálogos grandes esta operación puede tardar unos segundos.

## MariaDB local con Docker

Docker Compose inicia una instancia MariaDB vacía para desarrollo sin requerir `.env`:

```bash
docker compose up -d
```

Los valores de Docker son exclusivos para desarrollo local. Se pueden reemplazar con `MYSQL_ROOT_PASSWORD`, `MYSQL_DATABASE`, `MYSQL_USER` y `MYSQL_PASSWORD`. Para cargar un volcado privado al crear el contenedor, define `DB_SEED_FILE` antes del primer inicio. Los volcados SQL están ignorados por Git y no deben versionarse.

## Calidad

```bash
# Pruebas de comportamiento
uv run pytest -v --strict-markers -x

# Calidad estática de la aplicación
uv run ruff check .
uv run mypy src/

# Equivalente local de la CI
uv run ruff check . && uv run mypy src/ && uv run pytest -v --strict-markers -x
```

## Compilar para Windows

La guía completa está en [docs/windows7-build.md](docs/windows7-build.md). Como comprobación en Linux o macOS se puede ejecutar:

```bash
bash packaging/build.sh --dry-run
```

El ejecutable y el instalador de Windows son autofirmados, no están firmados por una autoridad certificadora pública. Windows SmartScreen o el antivirus pueden mostrar advertencias; verifica siempre la procedencia y el hash antes de ejecutarlos.

## Arquitectura

La aplicación se divide en cuatro capas:

| Capa | Responsabilidad |
| --- | --- |
| UI | Ventana principal, diálogo de conexión, resultados y filtros. |
| Sesión | Debounce, trabajos en segundo plano e historial de búsqueda. |
| Búsqueda | Normalización, sinónimos, ortografía, ranking y filtros. |
| Datos | Conexión MariaDB, repositorio y mapeo de filas. |

Consulta [docs/architecture.md](docs/architecture.md) para el diseño detallado.

## Búsqueda y ranking

El motor protege identificadores, normaliza y tokeniza la consulta, corrige alias aprobados, expande abreviaturas, filtra palabras vacías, busca coincidencias y aplica facetas antes de ordenar los resultados. La fórmula y los pesos están documentados en [docs/search-ranking.md](docs/search-ranking.md).

## Configuración

| Variable | Valor predeterminado | Descripción |
| --- | --- | --- |
| `DB_HOST` | `localhost` | Host de MariaDB/MySQL. |
| `DB_PORT` | `3306` | Puerto de MariaDB/MySQL. |
| `DB_NAME` | - | Nombre de la base de datos. |
| `DB_USER` | - | Usuario de solo lectura recomendado. |
| `DB_PASSWORD` | - | Contraseña de base de datos. |
| `LOCATION_ID` | `0` | Bodega o ubicación para el filtro de stock. |

La aplicación guarda preferencias no sensibles en `%APPDATA%/ConsultaProductos/config.json` en Windows o `~/.config/ConsultaProductos/config.json` en Linux.

## Estructura

```text
unicenta-product-search/
├── src/consulta_productos/  # Aplicación
├── tests/                   # Pruebas unitarias, integración y rendimiento
├── resources/               # Vocabulario, estilos y políticas de búsqueda
├── packaging/               # PyInstaller e Inno Setup
├── docs/                    # Arquitectura, base de datos y compilación
├── openspec/                # Especificaciones del producto
└── docker-compose.yml       # MariaDB local opcional
```

## Licencia

Proyecto personal; no está licenciado para redistribución.
