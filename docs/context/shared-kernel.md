# CONTEXT: shared-kernel

## Purpose
Define la seguridad (ACL y record rules multi-compañía/cartera), menús, secuencias, hooks/migraciones y helpers transversales usados por todos los contextos del módulo.

## Responsibilities
- Grupos (`security/groups.xml`) y permisos por modelo (`security/ir.model.access.csv`).
- Reglas `ir.rule` de aislamiento por compañía y cartera del contador.
- Menús (`views/menu.xml`), secuencias (`data/ir_sequence.xml`), parámetros y datos de usuario bot.
- `post_init_hook`, migración `19.0.1.5.0` y helper `tests/common.py` (`TaxGroupMixin`).
- Reportes base compartidos (`report/compliance_report.xml`, `report/vat_return_report.xml`).

## Public interface
- XML IDs de grupos (`l10n_ve_compliance_accountant`) y reglas de seguridad
- `hooks/post_init_hook.py` (`post_init_hook(env)`)
- `migrations/19.0.1.5.0/post-migrate.py` (`migrate(cr, version)`)
- `tests/common.py` — `TaxGroupMixin`

## Dependencies
- Internal: —
- External: `base`, `account`, `l10n_ve`

## Persistence / State
- Tablas Odoo estándar de seguridad/ir.* y datos de referencia; sin tablas de negocio propias.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- Toda query de negocio debe filtrar por `company_id`; existen reglas globales de compañía para varios modelos.
- `security/ir.model.access.csv.bak` presente en el árbol de archivos como residuo.
- `post_init_hook` es no-op defensivo (documentado).

## Last updated
2026-12-28 (skill 0.1.0)
