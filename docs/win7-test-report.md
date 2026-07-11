# Windows 7 SP1 Test Report — ConsultaProductos

## Build Information

| Field | Value |
|-------|-------|
| **Build version** | `{version}` |
| **Build date** | `{YYYY-MM-DD}` |
| **Build host OS** | `{e.g., Windows 10 22H2, Windows 11 23H2}` |
| **PyInstaller version** | `{version}` |
| **Python version** | `{version}` |
| **Test environment** | Windows 7 SP1 x64 (clean VM, no dev tools) |
| **VM snapshot taken before test?** | ☐ Yes / ☐ No |
| **Tester** | `{name}` |
| **Date of test** | `{YYYY-MM-DD}` |

---

## 1. Prerequisites Verification

| # | Check | Expected | Result |
|---|-------|----------|--------|
| 1.1 | Windows 7 SP1 (x64) | `winver` shows "Windows 7 SP1" and "Build 7601" | ☐ Pass / ☐ Fail |
| 1.2 | KB4474419 installed | SHA-2 code signing support for Python 3.8.x | ☐ Installed / ☐ Missing |
| 1.3 | Python 3.8.10 | `python --version` → `Python 3.8.10` | ☐ Pass / ☐ Fail |
| 1.4 | VS C++ 2019 Redist | `vcruntime140.dll` in `C:\Windows\System32\` | ☐ Found / ☐ Missing |
| 1.5 | Python launcher unchecked | `py --version` should fail (not installed) | ☐ Unchecked / ☐ Wrong |

### Notes

```
{Any issues found during prerequisites setup}
```

---

## 2. Installation

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 2.1 | Copy onedir | Copy `dist/consulta-productos/` to Win7 VM | All files copied, no permission errors | ☐ Pass / ☐ Fail | |
| 2.2 | Launch from Explorer | Double-click `consulta-productos.exe` | Window appears within 10 seconds | ☐ Pass / ☐ Fail | |
| 2.3 | Launch from Start Menu | Start → ConsultaProductos | App launches correctly | ☐ Pass / ☐ Fail | (if installer was used) |
| 2.4 | No console window | App runs without a background console | Only GUI window visible | ☐ Pass / ☐ Fail | |

### Notes

```
{Describe any startup errors, crashes, or delays}
```

---

## 3. Connection Dialog

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 3.1 | Open Connection dialog | Configuración → Conexión | Dialog opens with host, port, db, user, password fields | ☐ Pass / ☐ Fail | |
| 3.2 | Test connection (valid) | Enter valid DB credentials, click "Probar" | Success message; no crash | ☐ Pass / ☐ Fail | |
| 3.3 | Test connection (invalid) | Enter wrong password, click "Probar" | Error message; dialog stays open | ☐ Pass / ☐ Fail | |
| 3.4 | Cancel connection | Click "Cancelar" during/dialog open | Dialog closes, no changes applied | ☐ Pass / ☐ Fail | |
| 3.5 | Save connection | Enter valid creds, click "Aceptar" | Connection saved, dialog closes | ☐ Pass / ☐ Fail | |

### Notes

```
{Describe any UI rendering issues, field alignment problems, etc.}
```

---

## 4. Catalog Loading

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 4.1 | Auto-load on startup | Launch app with valid saved connection | Status shows "N productos" after initialization | ☐ Pass / ☐ Fail | |
| 4.2 | Progress indicator | Observe status bar during loading | Status updates or spinner shown | ☐ Pass / ☐ Fail | |
| 4.3 | Load timeout | Network unavailable during load | Graceful error message (no crash) | ☐ Pass / ☐ Fail | |

### Notes

```
{Catalog load time, any errors}
```

---

## 5. Search

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 5.1 | Basic search by name | Type a product name, press Enter | Results appear in table within 2 seconds | ☐ Pass / ☐ Fail | |
| 5.2 | Search by code | Type a partial/alphanumeric code | Matching products shown | ☐ Pass / ☐ Fail | |
| 5.3 | Empty search | Press Enter with empty search field | No crash; optionally shows all results or empty state | ☐ Pass / ☐ Fail | |
| 5.4 | No results | Type a string that matches nothing | "No se encontraron resultados" message | ☐ Pass / ☐ Fail | |
| 5.5 | Search with special chars | Type "ñ", accented characters, hyphens | Results show correctly; no encoding errors | ☐ Pass / ☐ Fail | |
| 5.6 | Rapid searches | Type 3+ quick queries in succession | Each search completes; no crash | ☐ Pass / ☐ Fail | |

### Notes

```
{Search performance, encoding issues, any rendering problems}
```

---

## 6. Facet Filtering

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 6.1 | Category facet | Click a category facet after search | Results narrow to selected category | ☐ Pass / ☐ Fail | |
| 6.2 | Multiple facets | Select 2+ facets simultaneously | Results narrow to intersection | ☐ Pass / ☐ Fail | |
| 6.3 | Clear facet | Click facet again or "Limpiar" | Results restore to original search | ☐ Pass / ☐ Fail | |
| 6.4 | Facet counts | Observe facet section | Each facet shows item count in parentheses | ☐ Pass / ☐ Fail | |
| 6.5 | Facet scroll | Many facets available | Scroll bar works, no visual clipping | ☐ Pass / ☐ Fail | |

### Notes

```
{Facet rendering, scroll, interaction}
```

---

## 7. Product Detail Dialog

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 7.1 | Open detail | Double-click a product row | Detail dialog opens with all fields | ☐ Pass / ☐ Fail | |
| 7.2 | Field rendering | Observe all fields in detail dialog | Every field has a label and value; no empty labels | ☐ Pass / ☐ Fail | |
| 7.3 | Null fields | Select a product with null optional fields | Null fields show "—" | ☐ Pass / ☐ Fail | |
| 7.4 | Scroll content | Detail content longer than dialog height | Scroll bar works; no content clipped | ☐ Pass / ☐ Fail | |
| 7.5 | Close dialog | Click "Cerrar" or press Escape | Dialog closes; main window remains | ☐ Pass / ☐ Fail | |
| 7.6 | Open multiple details | Open detail, close, open another | Each detail shows correct product data (no stale data) | ☐ Pass / ☐ Fail | |

### Notes

```
{Detail dialog rendering, data accuracy, any visual issues}
```

---

## 8. Sort & Results Table

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 8.1 | Sort ascending | Click a column header | Rows sorted ascending by that column | ☐ Pass / ☐ Fail | |
| 8.2 | Sort descending | Click same column header again | Rows sorted descending | ☐ Pass / ☐ Fail | |
| 8.3 | Multi-column sort | Shift-click second column | Secondary sort applied | ☐ Pass / ☐ Fail | (if supported) |
| 8.4 | Column resize | Drag column boundary | Column width changes smoothly | ☐ Pass / ☐ Fail | |
| 8.5 | Row count | Observe bottom status/header | Shows "N resultados" matching search | ☐ Pass / ☐ Fail | |

### Notes

```
{Sorting behavior, column interaction}
```

---

## 9. Settings Dialog

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 9.1 | Open Settings | Configuración → Preferencias | Settings dialog opens with General and Columnas tabs | ☐ Pass / ☐ Fail | |
| 9.2 | General tab | Observe General tab | Shows max_results, debounce, workers spinners | ☐ Pass / ☐ Fail | |
| 9.3 | Change max results | Increase max_results to a higher value | Value accepted; no validation error | ☐ Pass / ☐ Fail | |
| 9.4 | Columnas tab | Switch to Columnas tab | Shows checkbox list of visible columns | ☐ Pass / ☐ Fail | |
| 9.5 | Toggle columns | Uncheck a column | Column unchecked; change persisted | ☐ Pass / ☐ Fail | |
| 9.6 | Save settings | Change settings, click "Guardar" | Settings saved; apply immediately | ☐ Pass / ☐ Fail | |
| 9.7 | Cancel settings | Change settings, click "Cancelar" | Settings revert to previous values | ☐ Pass / ☐ Fail | |

### Notes

```
{Settings persistence, tab rendering}
```

---

## 10. Search Suggestions

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 10.1 | Suggestions appear | Type a partial product name/code | Suggestions dropdown appears (if enabled) | ☐ Pass / ☐ Fail | |
| 10.2 | Select suggestion | Click a suggestion | Search field filled; auto-searches | ☐ Pass / ☐ Fail | |
| 10.3 | Keyboard nav in suggestions | Arrow down/up through suggestion list | Focus moves through suggestions | ☐ Pass / ☐ Fail | |
| 10.4 | Suggestions with no results | Type something unique | No suggestions; no error | ☐ Pass / ☐ Fail | |

### Notes

```
{Suggestion quality, performance, keyboard interaction}
```

---

## 11. Window State & Restore

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 11.1 | Window position | Move window to a screen position, close, reopen | Window opens at same position | ☐ Pass / ☐ Fail | |
| 11.2 | Window size | Resize window, close, reopen | Window opens at same size | ☐ Pass / ☐ Fail | |
| 11.3 | Minimize | Minimize to taskbar | App minimizes, no crash | ☐ Pass / ☐ Fail | |
| 11.4 | Maximize | Maximize window | Window fills screen, content reflows | ☐ Pass / ☐ Fail | |
| 11.5 | Multiple monitors | Drag to secondary monitor, close, reopen | Opens on same monitor as when closed | ☐ Pass / ☐ Fail | (if available) |

### Notes

```
{Window behavior, monitor configuration}
```

---

## 12. Network Resilience

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 12.1 | Connection loss during search | Start search, disconnect network cable | Error message; no crash | ☐ Pass / ☐ Fail | |
| 12.2 | Reconnect after loss | Reconnect network, repeat search | Search works again; no restart needed | ☐ Pass / ☐ Fail | |
| 12.3 | Start without network | Launch app with no network | Graceful message about connection; app doesn't hang | ☐ Pass / ☐ Fail | |
| 12.4 | Network restore | Connect network while app is running | App detects connection on next interaction | ☐ Pass / ☐ Fail | |

### Notes

```
{Network behavior, error messages, recovery}
```

---

## 13. Clean Exit & Uninstall

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 13.1 | Close button | Click window close (X) | App closes; no crash | ☐ Pass / ☐ Fail | |
| 13.2 | Menu exit | Archivo → Salir (or equivalent) | App closes cleanly | ☐ Pass / ☐ Fail | |
| 13.3 | Ctrl+Q / Alt+F4 | Press keyboard shortcut | App closes; no orphaned processes | ☐ Pass / ☐ Fail | |
| 13.4 | Task Manager check | After close, check Task Manager | No `consulta-productos.exe` process remains | ☐ Pass / ☐ Fail | |
| 13.5 | Uninstall (if installed) | Run uninstaller from Start Menu | App removed cleanly; no leftover files | ☐ Pass / ☐ Fail | (only if installer was used) |
| 13.6 | AppData cleanup | Check `%LOCALAPPDATA%\ConsultaProductos\` after uninstall | Config files optionally removed | ☐ Pass / ☐ Fail | |

### Notes

```
{Exit behavior, process cleanup, uninstall}
```

---

## 14. Memory & Performance

| # | Test | Procedure | Expected Result | Result | Notes |
|---|------|-----------|-----------------|--------|-------|
| 14.1 | Memory on launch | Observe memory in Task Manager after launch | < 100 MB | ☐ Pass / ☐ Fail | |
| 14.2 | Memory after search | Run 5 searches, observe memory | Stable (no unbounded growth) | ☐ Pass / ☐ Fail | |
| 14.3 | Memory after detail dialogs | Open/close 10 product details | Memory returns to baseline | ☐ Pass / ☐ Fail | |
| 14.4 | CPU during idle | App open, no interaction for 30 seconds | < 1% CPU | ☐ Pass / ☐ Fail | |
| 14.5 | CPU during search | Execute a search | CPU spike resolves within 2 seconds | ☐ Pass / ☐ Fail | |

### Notes

```
{Memory usage, leaks, CPU}
```

---

## Summary

| Section | Tests Passed | Tests Failed | Tests Skipped | Coverage |
|---------|-------------|-------------|---------------|----------|
| 1. Prerequisites | /5 | /5 | /5 | % |
| 2. Installation | /4 | /4 | /4 | % |
| 3. Connection Dialog | /5 | /5 | /5 | % |
| 4. Catalog Loading | /3 | /3 | /3 | % |
| 5. Search | /6 | /6 | /6 | % |
| 6. Facet Filtering | /5 | /5 | /5 | % |
| 7. Product Detail Dialog | /6 | /6 | /6 | % |
| 8. Sort & Results Table | /5 | /5 | /5 | % |
| 9. Settings Dialog | /7 | /7 | /7 | % |
| 10. Search Suggestions | /4 | /4 | /4 | % |
| 11. Window State & Restore | /5 | /5 | /5 | % |
| 12. Network Resilience | /4 | /4 | /4 | % |
| 13. Clean Exit & Uninstall | /6 | /6 | /6 | % |
| 14. Memory & Performance | /5 | /5 | /5 | % |
| **Total** | **/70** | **/70** | **/70** | **%** |

### Overall Verdict

| Criteria | Value |
|----------|-------|
| **All critical tests pass?** | ☐ Yes / ☐ No |
| **Blocking issues found?** | ☐ None / ☐ List below |
| **Ready for production?** | ☐ Yes / ☐ No |
| **Signed off by** | `{name}` |
| **Date** | `{YYYY-MM-DD}` |

### Blocking Issues

```
{List any blocking issues that prevent sign-off. Include steps to reproduce.}
```

### Non-Blocking Issues

```
{List minor issues discovered during testing. Include screenshots or logs if available.}
```

---

## Appendix: Test Environment Details

| Detail | Value |
|--------|-------|
| CPU | `{e.g., Intel Core i5-3470 @ 3.20 GHz}` |
| RAM | `{e.g., 4 GB}` |
| Disk | `{e.g., 60 GB SSD, 30 GB free}` |
| Network | `{e.g., NAT, bridged, host-only}` |
| Virtualization | `{e.g., VirtualBox 7.0, VMware Workstation 17}` |
| Windows Updates | `{e.g., Fully updated to 2024-01}` |
| Antivirus | `{e.g., Windows Defender, none}` |

### Installed Software

```
List any software installed on the test VM beyond clean Windows 7 SP1.
```

---

## Appendix: DLL Verification

```batch
dumpbin /dependents dist\consulta-productos\consulta-productos.exe
```

| DLL | Present in onedir? | Notes |
|-----|-------------------|-------|
| `python38.dll` | ☐ Yes / ☐ No | |
| `vcruntime140.dll` | ☐ Yes / ☐ No | |
| `vcruntime140_1.dll` | ☐ Yes / ☐ No | |
| `msvcp140.dll` | ☐ Yes / ☐ No | |
| `Qt5Core.dll` | ☐ Yes / ☐ No | |
| `Qt5Gui.dll` | ☐ Yes / ☐ No | |
| `Qt5Widgets.dll` | ☐ Yes / ☐ No | |
| `Qt5Network.dll` | ☐ Yes / ☐ No | |
| `Qt5Svg.dll` | ☐ Yes / ☐ No | |
| `api-ms-win-core-path-l1-1-0.dll` | ☐ Yes / ☐ No | (KB4474419) |

---

*Template version: 1.0 · Generated from `docs/windows7-build.md` · Fill in all `{placeholders}` and ☐ checkboxes before submitting.*
