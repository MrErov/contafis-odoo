# CONTEXT: fiscal-calendar

## Purpose
Calcula vencimientos de obligaciones fiscales y parafiscales venezolanas a partir de las tablas SENIAT por último dígito del RIF, incluye corrimiento a día hábil bancario y generación idempotente de obligaciones por período.

## Responsibilities
- Mantener tablas SENIAT por año/literal (`a1`, `a2`, `est_islr`, `ret_islr`) y feriados bancarios.
- Calcular `due_date` según `l10n.ve.obligation.type` y cliente (quincenal, mensual, día fijo, ISLR).
- Generar obligaciones por ventana de meses y emitir alertas de vencimiento/calendario faltante.
- Gestionar pago/reopen de obligaciones y wizard de pago.
- Copiar el calendario de un año a otro con wizard.

## Public interface
- `l10n.ve.obligation.type` — configuración de reglas (tipo, `generation_months`, `tax_type`, tasa)
- `l10n.ve.obligation` — instancia por cliente/período; acciones `action_mark_paid`, `action_reopen`, `action_recalculate_due_dates`, `action_create_manual_alert`, crons `_cron_generate_obligations`, `_cron_generate_compliance_alerts`
- `l10n.ve.seniat.calendar.table` / `l10n.ve.seniat.calendar` — días de vencimiento por mes y dígito RIF
- `l10n.ve.bank.holiday` — feriados y chequeo de día bancario
- `l10n.ve.obligation.payment.wizard` — registro de pago (fecha, referencia, comprobante)
- `l10n.ve.copy.calendar.wizard` — copiar tablas a otro año

## Dependencies
- Internal: `compliance-clients`, `alerts`, `shared-kernel`
- External: `account`, `l10n_ve`

## Persistence / State
- Tablas Odoo `l10n_ve_obligation`, `l10n_ve_obligation_type`, `l10n_ve_seniat_calendar_table`, `l10n_ve_seniat_calendar`, `l10n_ve_bank_holiday`; datos 2026 precargados en `data/*.xml`.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- `obligation.py` (516 líneas) concentra cómputos, crons y alertas; `test_seniat_calendar.py` tiene 1731 líneas.
- Tablas 2026 `noupdate="1"`; tests de generación deben congelar fecha para no depender de la ventana del cron.

## Last updated
2026-12-28 (skill 0.1.0)
