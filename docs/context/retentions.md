# CONTEXT: retentions

## Purpose
Calcula retenciones venezolanas de IVA (75%), ISLR (3%) e IGTF (3%) sobre facturas de proveedor y genera comprobantes `l10n.retention`.

## Responsibilities
- Servicio de cálculo con tasas configurables por tipo de obligación y fallback por defecto.
- Generación idempotente de comprobantes por factura `in_invoice`.
- Secuencia de retención aislada por compañía (`RET-YYYY-NNNN`).
- Integración con botón "Generar retención" en `account.move`.

## Public interface
- `l10n.ve.retention.service` — `get_rate(tax_type, company=None)`, `calculate_amounts(move)`, `generate_retentions(move)`
- `l10n.retention` — comprobante; campos `company_id`, `partner_id`, `amount`, `invoice_id`
- `account.move` — `retention_ids`, `retention_amount`, `action_generate_retention()`

## Dependencies
- Internal: `vat-book` (extensión compartida de `account.move`), `shared-kernel`
- External: `account`, `l10n_ve`

## Persistence / State
- Tabla `l10n_retention`; secuencia por compañía en `data/ir_sequence.xml`.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- Comparte archivo `account_move.py` con `vat-book`: cualquier cambio en `_post` afecta ambos flujos.
- Tests de tasas y comprobantes en `tests/test_retention_service.py`.

## Last updated
2026-12-28 (skill 0.1.0)
