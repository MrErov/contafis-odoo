# CONTEXT: alerts

## Purpose
Motor de notificaciones por email y WhatsApp (`wa.me`) para vencimientos, documentos y eventos manuales, con deduplicación y envío por cron.

## Responsibilities
- Modelo `l10n.ve.alert` con tipos (vencimiento, expiración, manual, etc.) y canales.
- Generar URL `wa.me` y envío de email mediante plantillas `mail.template`.
- Ejecutar cron diario de alertas (`data/cron.xml`).
- Proveer acciones masivas de obligaciones (`data/obligation_bulk_actions.xml`) y vistas de análisis.

## Public interface
- `l10n.ve.alert` — `get_wa_url(partner)`, `_send_email()`, `_get_wa_text()`
- Plantillas: `data/mail_templates.xml`
- Server actions: `data/obligation_bulk_actions.xml`

## Dependencies
- Internal: `compliance-clients`, `shared-kernel`; llamadas desde `fiscal-calendar` y `cartelera-fiscal`
- External: `mail`, `requests` (no usado aquí; canal vía URL)

## Persistence / State
- Tabla `l10n_ve_alert`; templates `mail.template` y cron `ir.cron` creados por XML.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- `mail.template` Odoo 19 valida templates al actualizar el módulo; syntax QWeb/inline mezclada fue un fix de producción documentado en `SPEC.md`.
- `res.partner.mobile` no existe en Odoo 19; el envío WA resuelve el partner por otra vía.

## Last updated
2026-12-28 (skill 0.1.0)
