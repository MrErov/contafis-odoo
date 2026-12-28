# CONTEXT: cartelera-fiscal

## Purpose
Lleva el control mensual de la cartelera fiscal documental (36 tipos C01–C36) por cliente, con snapshots por mes y evidencias fotográficas que actualizan el estado del documento.

## Responsibilities
- Modelo `l10n.ve.cartelera.status` (snapshot mensual por cliente con estado de cada documento).
- Generar snapshots mensuales (manual y por cron).
- Gestionar evidencias `l10n.ve.cartelera.evidence` con compresión y límite de tamaño.
- Wizard de captura/subida de evidencia y transición automática de estado.

## Public interface
- `l10n.ve.cartelera.status` — `generate_snapshot(client_id, year, month, statuses=None)`, `generate_snapshot_all_clients`, `_cron_generate_monthly_snapshot`
- `l10n.ve.cartelera.evidence` — adjunto y vínculo al snapshot
- `l10n.ve.cartelera.evidence.wizard` — carga desde vista cliente

## Dependencies
- Internal: `compliance-clients`, `alerts`, `shared-kernel`
- External: `mail` (chatter/attachments), PIL opcional (compresión de imagen)

## Persistence / State
- Tablas `l10n_ve_cartelera_status`, `l10n_ve_cartelera_evidence`; filestore para imágenes; tipos C01–C36 en `data/document_type_cartelera.xml`.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- Vistas kanban usan URLs directas `/web/image/...` en lugar de helpers OWL no disponibles en Odoo 19.
- Alimentado por la rama `cartelera` del importador Excel (`excel-import`).

## Last updated
2026-12-28 (skill 0.1.0)
