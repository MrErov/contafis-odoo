# CONTEXT: vat-book

## Purpose
Mantiene el Libro de Compras/Ventas de IVA y la Planilla IVA 99030 (Forma 99030 SENIAT), generados desde facturas Odoo o desde Excel, con exportación a XLSX y PDF.

## Responsibilities
- Líneas `l10n.ve.vat.book.line` multi-tasa con trazabilidad (`source`, `modified_by`).
- Sincronización automática desde `account.move` al publicar (`_post`) y regeneración manual.
- Wizard de generación desde facturas y wizard de factura física rápida.
- Planilla `l10n.ve.vat.return` (48 ítems), arrastre de excedente y reporte PDF.
- Exportación Excel de libro y planilla; helpers de encabezados y códigos de operación.

## Public interface
- `l10n.ve.vat.book.line` — `create_from_move(move)`, `_get_operation_code(rate_type, book_type)`, `write()`
- `l10n.ve.vat.book.generate` — generación desde `account.move`
- `l10n.ve.vat.return` — `action_load_from_book`, `action_calculate`
- `l10n.ve.vat.book.export.wizard` — exportación XLSX
- `l10n.ve.physical.invoice.wizard` / `l10n.ve.regenerate.confirm.wizard`
- Extensiones: `account.move` (`_generate_vat_book_line`, `_post`, `button_draft`, `action_regenerate_vat_book_line`), `account.tax` (`l10n_ve_tax_type`), `account.chart.template`

## Dependencies
- Internal: `compliance-clients`, `shared-kernel`, `retentions` (vínculo en `account.move`)
- External: `account`, `l10n_ve`, `openpyxl`

## Persistence / State
- Tablas `l10n_ve_vat_book_line`, `l10n_ve_vat_return`, `l10n_ve_vat_book_generate`; impuestos SENIAT en `data/account_tax_data.xml`; secuencias en `data/ir_sequence.xml`.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- `account.move._post()` solo genera líneas para compañías con `account_fiscal_country_id` VE.
- `post_init_hook` es defensivo/no-op; `source` nace con default `manual`.
- Reglas de op_code y multi-tasa documentadas en `data/vat_book_headers.py` y tests de paridad/roundtrip.

## Last updated
2026-12-28 (skill 0.1.0)
