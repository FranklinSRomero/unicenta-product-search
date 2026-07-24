#!/usr/bin/env bash
# ============================================================================
# build.sh — Build pipeline para ConsultaProductos
# ============================================================================
#
# Pipeline completo: clean → freeze → zip → installer
#
# Requisitos:
#   - Python 3.8 + uv (o pip) con dependencias instaladas
#   - PyInstaller 6.3+ (instalado via pip)
#   - Inno Setup 6+ (iscc en PATH, solo Windows)
#   - bash 4+ / MSYS2 (Windows) o WSL (Linux)
#
# Uso:
#   bash packaging/build.sh             # Build completo
#   bash packaging/build.sh --dry-run   # Validar sin ejecutar
#   bash packaging/build.sh --skip-iss  # Solo PyInstaller + zip
#
# Exit codes:
#   0 = exito
#   1 = error de dependencia
#   2 = error de PyInstaller
#   3 = error de compresion
#   4 = error de Inno Setup
# ============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
DIST_DIR="$PROJECT_ROOT/dist"
BUILD_DIR="$PROJECT_ROOT/build"
ONEDIR_NAME="consulta-productos"
PYTHON=(python3)

# Flags
DRY_RUN=false
SKIP_ISS=false
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=true ;;
        --skip-iss) SKIP_ISS=true ;;
    esac
done

# --- Colores para logging ---
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info()  { echo -e "${BLUE}[INFO]${NC}  $*"; }
log_ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }

# ============================================================================
# Fase 0: Validacion de herramientas
# ============================================================================
validate_tools() {
    log_info "Fase 0: Validando herramientas..."

    # Preferir el entorno bloqueado del proyecto cuando uv está disponible.
    if command -v uv &>/dev/null; then
        PYTHON=(uv run python)
        log_ok "uv disponible"
    elif ! command -v python3 &>/dev/null; then
        log_error "python3 no encontrado"
        return 1
    else
        log_warn "uv no encontrado, usando python3 global"
    fi

    local py_version
    py_version=$("${PYTHON[@]}" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    log_ok "Python $py_version"

    # PyInstaller
    if ! "${PYTHON[@]}" -c "import PyInstaller" 2>/dev/null; then
        log_error "PyInstaller no instalado. Ejecute: uv sync o pip install pyinstaller"
        return 1
    fi
    local pi_version
    pi_version=$("${PYTHON[@]}" -c "import PyInstaller; print(PyInstaller.__version__)")
    log_ok "PyInstaller $pi_version"

    # Inno Setup (solo en Windows para build completo)
    if [ "$SKIP_ISS" = false ] && [ "$DRY_RUN" = false ]; then
        if command -v iscc &>/dev/null; then
            log_ok "Inno Setup (iscc) disponible"
        elif [ -f "/c/Program Files (x86)/Inno Setup 6/ISCC.exe" ]; then
            log_ok "Inno Setup (ISCC.exe) encontrado"
        else
            log_warn "Inno Setup no encontrado. Use --skip-iss o instale Inno Setup 6+"
            log_warn "Descargar: https://jrsoftware.org/isdl.php"
            if [ "$DRY_RUN" = false ]; then
                SKIP_ISS=true
            fi
        fi
    fi

    log_ok "Validacion completa"
}

# ============================================================================
# Fase 1: Clean
# ============================================================================
phase_clean() {
    log_info "Fase 1: Limpiando builds anteriores..."

    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY-RUN] rm -rf $DIST_DIR $BUILD_DIR"
        return 0
    fi

    rm -rf "$DIST_DIR" "$BUILD_DIR"
    mkdir -p "$DIST_DIR"
    log_ok "Directorios dist/ y build/ limpiados"
}

# ============================================================================
# Fase 2: Version
# ============================================================================
phase_version() {
    log_info "Fase 2: Extrayendo version..."

    if [ "$DRY_RUN" = true ]; then
        VERSION="0.1.1"
        log_info "[DRY-RUN] Version: $VERSION"
        return 0
    fi

    VERSION=$("${PYTHON[@]}" -c "
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from scripts.build_helpers import get_version
print(get_version())
" 2>/dev/null) || VERSION=""

    if [ -z "$VERSION" ]; then
        # Fallback: leer pyproject.toml directamente
        VERSION=$("${PYTHON[@]}" -c "
import re
with open('$PROJECT_ROOT/pyproject.toml') as f:
    for line in f:
        m = re.match(r'^version\s*=\s*\"([^\"]+)\"', line)
        if m:
            print(m.group(1))
            break
" 2>/dev/null) || VERSION="0.0.0"
    fi

    log_ok "Version: $VERSION"
    export VERSION
}

# ============================================================================
# Fase 3: Freeze (PyInstaller)
# ============================================================================
phase_freeze() {
    local spec_path="$SCRIPT_DIR/consulta-productos.spec"

    log_info "Fase 3: Ejecutando PyInstaller..."

    if [ ! -f "$spec_path" ]; then
        log_error "Spec no encontrado: $spec_path"
        return 2
    fi

    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY-RUN] pyinstaller $spec_path --noconfirm --clean"
        return 0
    fi

    log_info "Usando spec: $spec_path"
    cd "$PROJECT_ROOT"

    if "${PYTHON[@]}" -m PyInstaller "$spec_path" --noconfirm --clean; then
        log_ok "PyInstaller completado exitosamente"
    else
        log_error "PyInstaller fallo"
        return 2
    fi
}

# ============================================================================
# Fase 4: Zip (para CI artifact)
# ============================================================================
phase_zip() {
    local onedir_path="$DIST_DIR/$ONEDIR_NAME"

    log_info "Fase 4: Comprimiendo onedir..."

    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY-RUN] zip -r \"$DIST_DIR/$ONEDIR_NAME.zip\" \"$ONEDIR_NAME\""
        return 0
    fi

    if [ ! -d "$onedir_path" ]; then
        log_error "Onedir no encontrado: $onedir_path"
        return 3
    fi

    cd "$DIST_DIR"
    if zip -r "$ONEDIR_NAME.zip" "$ONEDIR_NAME" -q; then
        local zip_size
        zip_size=$(du -h "$ONEDIR_NAME.zip" | cut -f1)
        log_ok "Archivo zip creado: $ONEDIR_NAME.zip ($zip_size)"
    else
        log_error "Error al crear zip"
        return 3
    fi
}

# ============================================================================
# Fase 5: Installer (Inno Setup)
# ============================================================================
phase_installer() {
    local iss_path="$SCRIPT_DIR/installer.iss"

    log_info "Fase 5: Compilando instalador Inno Setup..."

    if [ "$SKIP_ISS" = true ]; then
        log_warn "Inno Setup omitido (--skip-iss)"
        return 0
    fi

    if [ ! -f "$iss_path" ]; then
        log_error "Script ISS no encontrado: $iss_path"
        return 4
    fi

    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY-RUN] iscc \"$iss_path\""
        return 0
    fi

    # Buscar iscc
    local ISCC_CMD=""
    if command -v iscc &>/dev/null; then
        ISCC_CMD="iscc"
    elif [ -f "/c/Program Files (x86)/Inno Setup 6/ISCC.exe" ]; then
        ISCC_CMD="/c/Program Files (x86)/Inno Setup 6/ISCC.exe"
    else
        log_warn "Inno Setup no encontrado. Instale Inno Setup 6+."
        log_warn "El onedir y zip ya estan listos en: $DIST_DIR"
        SKIP_ISS=true
        return 0
    fi

    cd "$PROJECT_ROOT"
    if "$ISCC_CMD" "$iss_path"; then
        log_ok "Instalador compilado exitosamente"
    else
        log_error "Error al compilar instalador"
        return 4
    fi
}

# ============================================================================
# Fase 6: Reporte final
# ============================================================================
phase_report() {
    echo ""
    echo "=============================================="
    echo "  Build Report — ConsultaProductos"
    echo "=============================================="
    echo "  Version:    $VERSION"
    echo ""

    if [ -d "$DIST_DIR/$ONEDIR_NAME" ]; then
        local onedir_size
        onedir_size=$(du -sh "$DIST_DIR/$ONEDIR_NAME" | cut -f1)
        echo "  Onedir:     $DIST_DIR/$ONEDIR_NAME/  ($onedir_size)"
    fi

    if [ -f "$DIST_DIR/$ONEDIR_NAME.zip" ]; then
        local zip_size
        zip_size=$(du -h "$DIST_DIR/$ONEDIR_NAME.zip" | cut -f1)
        echo "  Zip:        $DIST_DIR/$ONEDIR_NAME.zip  ($zip_size)"
    fi

    # Buscar installer
    local installer
    installer=$(ls "$DIST_DIR/"*Setup*.exe 2>/dev/null | head -1)
    if [ -n "$installer" ]; then
        local inst_size
        inst_size=$(du -h "$installer" | cut -f1)
        echo "  Installer:  $installer  ($inst_size)"
    fi

    echo ""
    echo "  Estado:     ${GREEN}EXITOSO${NC}"
    echo "=============================================="
}

# ============================================================================
# Main
# ============================================================================
main() {
    local exit_code=0

    echo ""
    echo "=============================================="
    if [ "$DRY_RUN" = true ]; then
        echo "  Build Pipeline (DRY RUN)"
    else
        echo "  Build Pipeline — ConsultaProductos"
    fi
    echo "=============================================="
    echo ""

    validate_tools || return $?

    phase_clean || return $?
    phase_version || return $?
    phase_freeze || exit_code=$?
    if [ $exit_code -ne 0 ]; then return $exit_code; fi

    phase_zip || exit_code=$?
    if [ $exit_code -ne 0 ] && [ $exit_code -ne 3 ]; then return $exit_code; fi

    phase_installer || exit_code=$?
    if [ $exit_code -ne 0 ] && [ $exit_code -ne 4 ]; then return $exit_code; fi

    if [ "$DRY_RUN" = false ]; then
        phase_report
    fi

    if [ "$SKIP_ISS" = true ] && [ "$DRY_RUN" = false ]; then
        log_warn "Build parcial: instalador no generado (Inno Setup no disponible en este host)"
    fi

    log_ok "Pipeline completado (codigo: $exit_code)"
    return $exit_code
}

main "$@"
