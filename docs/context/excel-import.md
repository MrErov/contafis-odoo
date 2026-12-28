# CONTEXT: excel-import

## Purpose
Centraliza la importación masiva desde Excel hacia los modelos del módulo (obligaciones, documentos, clientes, cartelera fiscal, libro de compras/ventas y conciliación ISLR) con validación en 3 niveles y upsert idempotente.

## Responsibilities
- Wizard `l10n.ve.import.wizard` con tipos de importación y plantillas descargables.
- Parseo dinámico de encabezados y líneas de preview (`l10n.ve.import.line`, `l10n.ve.import.mapping`).
- Validación referencial y de negocio, manejo de errores por fila con savepoints.
- Log de auditoría de importaciones (`l10n.ve.import.log`).

## Public interface
- `l10n.ve.import.wizard` — acción de importar, tipos (`obligations`, `documents`, `clients`, `retentions`, `cartelera`, `vat_book_purchase`, `vat_book_sale`, `vat_book_both`, conciliación ISLR)
- `l10n.ve.import.line`, `l10n.ve.import.mapping`, `l10n.ve.import.log`

## Dependencies
- Internal: `compliance-clients`, `fiscal-calendar`, `cartelera-fiscal`, `vat-book`, `islr-reconciliation`, `shared-kernel`
- External: `openpyxl`

## Persistence / State
- Tabla `l10n_ve_import_log`; el resto son `TransientModel`; fixtures reales en `tests/fixtures/*.xlsx`.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- `models/import_wizard.py` tiene 1952 líneas y concentra todos los parsers/ramas.
- Contrato de parsers/validación documentado en skill `contafis-excel-parsers`.

## Last updated
2026-12-28 (skill 0.1.0)
