# ui-dialogs Specification

## Purpose

Product detail, database connection configuration, and About dialog boxes for the PyQt5 desktop UI. Activated from MainWindow menus/double-click.

## Requirements

### FR-UI-01: ProductDetailDialog

The system SHALL display a modal dialog with full product details when the user double-clicks a product row in ResultView.

#### Scenario: Happy path — double-click product

- GIVEN the user has search results displayed in ResultView
- WHEN the user double-clicks a product row
- THEN a ProductDetailDialog SHALL open with the product's id, name, code, reference, category, supplier, price_sell, stock_total, uom, texttip, and memodate
- AND the dialog SHALL be modal and centered on the parent window

#### Scenario: Edge case — product with missing fields

- GIVEN a product has empty reference, null supplier_id, and null uom_id
- WHEN the user double-clicks it
- THEN the dialog SHALL show "—" for empty/null fields without crashing

### FR-UI-02: AboutDialog

The system SHALL display an About dialog from a Help > About menu action.

#### Scenario: Happy path — menu activation

- GIVEN the application is running
- WHEN the user selects Ayuda > Acerca de
- THEN a modal dialog SHALL display app name, version, Python version, PyQt5 version
- AND a "Cerrar" button SHALL close the dialog

### FR-UI-03: ConnectionDialog

The system SHALL provide a modal dialog for editing database connection parameters at startup or on demand.

#### Scenario: Happy path — configure and connect

- GIVEN ConnectionDialog is open with fields host, port, database, user, password, location_id
- WHEN the user fills valid values and clicks "Conectar"
- THEN the system SHALL attempt a MariaDB connection
- AND on success SHALL close the dialog and pass the config to MainWindow

#### Scenario: Connection failure

- GIVEN the user enters invalid credentials
- WHEN the user clicks "Conectar"
- THEN the dialog SHALL display a QMessageBox.critical with the error message
- AND the dialog SHALL remain open for correction

#### Scenario: Cancel preserves current config

- GIVEN editable settings exist
- WHEN the user clicks "Cancelar"
- THEN the dialog SHALL close without modifying AppConfig
- AND the application SHALL continue with the existing configuration

### NFR-UI-01: Dialog style consistency

All dialogs SHALL use the application's loaded styles.qss stylesheet. Each dialog SHALL respect the parent window modality.

### NFR-UI-02: Keyboard navigation

All dialogs SHALL support Tab-key focus traversal and Enter/Escape for default/cancel actions.
