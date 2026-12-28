# Repository Overview

## Stack
- Languages: Python 3.10+/3.12 (Odoo addon), JavaScript (OWL + Playwright E2E), XML (Odoo views/reports), Node.js (docs/E2E tooling), Shell (VPS setup)
- Frameworks: Odoo 19.0 Community (`base`, `account`, `mail`, `l10n_ve`), Playwright 1.x, openpyxl
- Package manager: Docker images (`odoo:19.0`, `postgres:15-alpine`) for backend; npm (`package.json`) for E2E and guide tooling
- Runtime services (dev): `web` (Odoo, `--workers=2`), `nginx` (port 8090), `db` (PostgreSQL 15)
- Runtime services (prod): `db`, `odoo`, `chromadb`, `assistant` (sibling repo `../contafis-assistant`), `nginx`

## Bounded contexts
1. `fiscal-calendar` — `addons/l10n_ve_compliance_manager/models/{seniat_calendar,bank_holiday,obligation_type,obligation,obligation_payment_wizard}.py` — Cálculo de vencimientos SENIAT/ISLR por RIF, generación de obligaciones y registro de pagos
2. `compliance-clients` — `addons/l10n_ve_compliance_manager/models/{compliance_client,institution,document_type,document,res_partner}.py` — Cartera de clientes, instituciones y catálogo documental
3. `alerts` — `addons/l10n_ve_compliance_manager/models/alert.py` + `data/{mail_templates,cron,obligation_bulk_actions}.xml` — Alertas por email/WhatsApp y acciones masivas
4. `cartelera-fiscal` — `addons/l10n_ve_compliance_manager/models/{cartelera_status,cartelera_evidence,cartelera_evidence_wizard}.py` — Snapshots mensuales de cartelera y evidencias fotográficas
5. `vat-book` — `addons/l10n_ve_compliance_manager/models/{vat_book_line,vat_book_generate,vat_book_headers,vat_book_export_wizard,vat_return,account_move,account_tax,account_chart_template,physical_invoice_wizard,regenerate_confirm_wizard}.py` — Libro de Compras/Ventas, Planilla IVA 99030 y sincronización con `account.move`
6. `retentions` — `addons/l10n_ve_compliance_manager/models/{retention,retention_service}.py` — Cálculo y comprobantes de retención IVA/ISLR/IGTF
7. `excel-import` — `addons/l10n_ve_compliance_manager/models/{import_wizard,import_line,import_mapping,import_log}.py` — Importación Excel genérica (obligaciones, documentos, clientes, cartelera, libro IVA, ISLR)
8. `islr-reconciliation` — `addons/l10n_ve_compliance_manager/models/islr_conciliation.py` + `report/islr_conciliation_report.xml` — Conciliación fiscal ISLR y reporte PDF
9. `ai-assistant` — `addons/l10n_ve_compliance_manager/models/{discuss_channel,assistant_token,chat_history,digitize_wizard,digitize_batch_line,digitize_line,digitize_client,res_config_settings,res_users,ir_http}.py` + `static/src/{discuss,digitize}` — Bot en Discuss, token firmado y digitalización de facturas vía `contafis-assistant`
10. `shared-kernel` — `addons/l10n_ve_compliance_manager/{security,hooks,migrations}` + `views/menu.xml` + `tests/common.py` — ACLs, reglas multi-compañía, menús, secuencias y helpers de test
11. `e2e-testing` — `tests/e2e/`, `playwright.config.js`, `scripts/capture-screenshots.js` — Pruebas E2E Playwright y capturas de guía
12. `devops` — `docker-compose*.yml`, `.github/workflows/`, `config/`, `.pre-commit-config.yaml`, `pyproject.toml`, `ruff.toml` — Orquestación Docker, CI/CD y lint
13. `user-guide` — `docs/guia-usuario/`, `docs/capacidades/`, `SPEC.md`, `CHANGELOG.md` — Documentación funcional y guía PDF
14. `specs-governance` — `specs/`, `.poseidon/`, `.agents/`, `.opencode/`, `AGENTS.md` — Specs Poseidon, skills y reglas de agente

## Global commands
- Install: `docker compose run --rm web odoo -d contea -i l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test (backend): `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Test (E2E): `npm run test:e2e` (requires `ODOO_URL`, default `http://localhost:8090`)
- Lint: `ruff check addons/l10n_ve_compliance_manager` / `pre-commit run --all-files`
- Run: `docker compose up -d`

## Phase 0 status
- [x] Reconnaissance
- [x] Contexts detected (14)
- [x] Per-context documentation
- [x] Dependency map
- [x] Risk register

## Handoff → Phase 1
Mandatory reading for `01-sdd-spec-writer`:
- `docs/context/00-overview.md`
- `docs/context/01-dependency-map.md`
- `docs/context/<user-story-context>.md`
