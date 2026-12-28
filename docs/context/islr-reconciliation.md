# CONTEXT: islr-reconciliation

## Purpose
Gestiona la conciliación financiera y fiscal de ISLR por cliente/año: importa desde Excel, valida advertencias y genera un PDF de conciliación formal.

## Responsibilities
- Modelos `l10n.ve.islr.reconciliation` y `l10n.ve.islr.reconciliation.line` (10 rubros).
- Parser de hoja CONCILIACIÓN con recálculo de totales y validación de identidad contable/fiscal.
- Ciclo de vida borrador → validada (adjunta PDF) → revertir.
- Reglas de advertencia (descuadres, preceptos legales, 10% sueldos directivos).

## Public interface
- `l10n.ve.islr.reconciliation` — acciones validar/revertir, importación desde Excel
- `l10n.ve.islr.reconciliation.line`
- Reporte QWeb `islr_conciliation_report`

## Dependencies
- Internal: `compliance-clients`, `shared-kernel`; consumido por `excel-import`
- External: `account`, `mail` (adjuntos), `openpyxl`

## Persistence / State
- Tablas `l10n_ve_islr_reconciliation`, `l10n_ve_islr_reconciliation_line`; PDF adjunto en filestore.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- `islr_conciliation.py` (628 líneas) incluye parser y lógica de modelo juntos.
- Constraint único cliente + compañía + año.

## Last updated
2026-12-28 (skill 0.1.0)
