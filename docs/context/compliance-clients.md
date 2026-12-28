# CONTEXT: compliance-clients

## Purpose
Gestiona la cartera multi-cliente del contador: cada cliente representa una empresa a la que se le hace seguimiento de cumplimiento fiscal, documental y de alertas.

## Responsibilities
- Modelo `l10n.ve.compliance.client` con RIF, dígito verificador, score de cumplimiento y estado.
- Catálogo de instituciones obligatorias (`l10n.ve.institution`) y tipos de documento (`l10n.ve.document.type`).
- Documentos legales por cliente y su vigencia (`l10n.ve.document`).
- Extensión de `res.partner` con relación a clientes de cumplimiento.
- Vistas kanban/list/form y acciones de navegación a cartelera, obligaciones y brechas.

## Public interface
- `l10n.ve.compliance.client` — campos `rif`, `rif_last_digit`, `accountant_id`, `company_id`; acciones `action_open_cartelera_gaps`, `action_generate_obligations`
- `l10n.ve.institution`, `l10n.ve.document.type`, `l10n.ve.document`
- `res.partner` — `compliance_client_ids`, `compliance_status`, `document_ids`

## Dependencies
- Internal: `shared-kernel` (reglas de cartera y compañía)
- External: `account`, `mail`, `l10n_ve`

## Persistence / State
- Tablas `l10n_ve_compliance_client`, `l10n_ve_institution`, `l10n_ve_document_type`, `l10n_ve_document`; catálogo en `data/institution_data.xml`, `data/document_type_cartelera.xml`.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- Es el contexto con mayor fan-in: casi todos los demás modelos filtran por `client_id` y `client_id.company_id`.
- Cómputos de score y HTML de cartelera viven en `compliance_client.py` y cruzan con `cartelera_status`.

## Last updated
2026-12-28 (skill 0.1.0)
