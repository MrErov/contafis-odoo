# Risk Register

| ID | Context | Risk | Evidence | Severity |
|----|---------|------|----------|----------|
| R1 | excel-import | Monolito de importación con múltiples ramas de dominio | `models/import_wizard.py` tiene 1952 líneas y es el archivo más grande del addon | high |
| R2 | compliance-clients | Alto fan-in: `l10n.ve.compliance.client` es referenciado por casi todos los contextos | `ir_rule.xml` y modelos de obligaciones, documentos, alertas, cartelera e ISLR dependen de `client_id` | high |
| R3 | devops | Deploy de producción depende de un repo hermano ausente del checkout | `docker-compose.prod.yml` usa `build.context: ../contafis-assistant` | high |
| R4 | ai-assistant | Integración HTTP externa sin contract tests del servicio | `discuss_channel.py` y `digitize_client.py` llaman URLs configurables vía `requests.post`; el backend puede responder 503 si el corpus no está ingerido | medium |
| R5 | shared-kernel | Reglas de seguridad y visibilidad dispersas entre ACL y múltiples `ir.rule` | `security/ir.model.access.csv` (88 líneas) + `security/ir_rule.xml` (186 líneas) definen cartera y compañía por modelo | medium |
| R6 | vat-book / retentions | Acoplamiento bidireccional en extensión de `account.move` | `account_move.py` invoca libro IVA y retenciones; `retention_service.py` y `vat_book_line.py` dependen de `move` | medium |
| R7 | e2e-testing | E2E depende de stack levantado y base con datos; hay fallo registrado en artifacts | `test-results/wizard_physical_invoice-.../error-context.md` y `playwright-report/` presentes en el repo | medium |
| R8 | user-guide | Guía PDF y capturas pueden quedar desincronizadas del código | `docs/guia-usuario/guia-usuario.pdf` (80 páginas) generado por `scripts/build-guide.js` y `scripts/capture-screenshots.js` | low |
| R9 | specs-governance | Specs históricos SDD retirados; solo queda `specs/README.md` | Commit `c2af403` retira flujo SDD legado; carpeta `specs/` sin `*.spec.md` activos | low |
| R10 | shared-kernel | Migración y `post_init_hook` con lógica defensiva de propósito limitado | `hooks/post_init_hook.py` es no-op práctico; `migrations/19.0.1.5.0/post-migrate.py` limpia credenciales legacy | low |
| R11 | devops | Working tree con artefactos no versionados de Poseidon | `git status` muestra `?? .poseidon/` | low |

## Uncovered zones
- `addons/l10n_ve_compliance_manager/static/src/discuss/` y `static/src/digitize/` (OWL/JS sin tests unitarios propios; solo cubiertos parcialmente por E2E)
- `addons/l10n_ve_compliance_manager/controllers/` (vacío por diseño)
- `addons/l10n_ve_compliance_manager/migrations/` (sin test de migración)
- `scripts/` (`build-guide.js`, `capture-screenshots.js`, `setup-vps.sh`, `test_digitize_real.py`) sin pruebas automatizadas
- `config/nginx/` y `docker-compose.prod.yml` sin validación de configuración en CI (CI omite build)

## Change hotspots (if git available)
- `.github/workflows/ci.yml` (27 commits en últimos 200)
- `SPEC.md` (23)
- `addons/l10n_ve_compliance_manager/tests/__init__.py` (20)
- `addons/l10n_ve_compliance_manager/__manifest__.py` (20)
- `README.md` (19)
- `addons/l10n_ve_compliance_manager/models/digitize_wizard.py` (15)
- `addons/l10n_ve_compliance_manager/tests/test_seniat_calendar.py` (14)
- `addons/l10n_ve_compliance_manager/models/obligation.py` (12)
- `addons/l10n_ve_compliance_manager/models/discuss_channel.py` (11)
- `addons/l10n_ve_compliance_manager/models/import_wizard.py` (9)
