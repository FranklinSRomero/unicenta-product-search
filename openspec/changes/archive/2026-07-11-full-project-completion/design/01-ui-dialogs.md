# Design: UI Dialogs

## Technical Approach

Three modal `QDialog` subclasses following existing PyQt5 patterns: `ProductDetailDialog`, `AboutDialog`, `ConnectionDialog`. Each inherits parent's `QApplication` stylesheet, uses `self.setWindowFlags(Qt.Dialog)` for modality, and supports Tab/Enter/Escape navigation per NFR-UI-02.

## Architecture Decisions

### Decision: Class hierarchy

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Single Dialog base class + subclasses | Minimal boilerplate, all inherit modal patterns | ✅ `_BaseDialog(QDialog)` |
| Factory function per dialog | Less OOP, but no shared behavior | ❌ |

**Rationale**: A `_BaseDialog` (private) provides `_apply_stylesheet()`, `_setup_buttons(button_specs)`, and `center_on_parent()` — reused by all 3 dialogs.

### Decision: DB connection test threading

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Synchronous test_connection() in GUI thread | Blocks UI for seconds | ❌ |
| `QThread` + signal on completion | Responsive, matches existing pattern | ✅ |

**Rationale**: `ConnectionDialog.connect()` runs `DatabaseConnection.test_connection()` in a `QThread`, emits `connection_result(bool, error_msg)`. Dialog shows a "Conectando..." spinner label during the test.

## Data Flow

```
MainWindow._on_product_activated(product)
  └── ProductDetailDialog(product, parent) → .exec_()
      └── Displays all Product fields, handles None → "—"

MainWindow menu action "Ayuda > Acerca de"
  └── AboutDialog(parent) → .exec_()
      └── QApplication.applicationName(), .applicationVersion(), sys.version, Qt.PYQT_VERSION_STR

MainWindow menu action "Configuración > Conexión"
  └── ConnectionDialog(settings.database, parent) → .exec_()
      ├── "Conectar" → QThread → test_connection()
      │   ├── Success → emit accepted, update AppConfig
      │   └── Fail → QMessageBox.critical, dialog stays open
      └── "Cancelar" → reject(), no AppConfig mutation
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `src/consulta_productos/ui/dialogs/__init__.py` | Modify | Export `ProductDetailDialog`, `AboutDialog`, `ConnectionDialog` |
| `src/consulta_productos/ui/dialogs/product_detail.py` | Create | Modal detail dialog with labeled fields + scroll area |
| `src/consulta_productos/ui/dialogs/about_dialog.py` | Create | App info, versions, close button |
| `src/consulta_productos/ui/dialogs/connection_dialog.py` | Create | DB connection form with test button and threaded connect |
| `src/consulta_productos/ui/main_window.py` | Modify | Wire product_activated → ProductDetailDialog; add menu bar with Ayuda and Configuración menus |
| `tests/unit/test_dialogs.py` | Create | Unit tests for all 3 dialogs |

## Interfaces / Contracts

```python
class ProductDetailDialog(QDialog):
    def __init__(self, product: Product, parent: Optional[QWidget] = None) -> None: ...

class AboutDialog(QDialog):
    def __init__(self, parent: Optional[QWidget] = None) -> None: ...

class ConnectionDialog(QDialog):
    connection_accepted = pyqtSignal(DatabaseConfig)

    def __init__(self, config: DatabaseConfig, parent: Optional[QWidget] = None) -> None: ...
    # If accepted: dialog closes, signal emitted with (possibly modified) config
    # If rejected: dialog closes, no mutation
```

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| Unit | ProductDetailDialog renders all fields | Create Product with empty/missing fields, verify QLabel text shows "—" |
| Unit | AboutDialog shows version strings | Verify labels contain expected app name + version |
| Unit | ConnectionDialog validates form inputs | Mock `test_connection` success/failure, verify accept/reject |
| Unit | Keyboard navigation (Tab/Enter/Escape) | Use `QTest.keyClick` on each dialog |
| Integration | ConnectionDialog → MainWindow wire | Open from menu, verify signal connects to re-init |
