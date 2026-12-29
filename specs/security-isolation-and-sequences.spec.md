---
template: spec
version: 0.1.0
phase: 1
consumed_by: [01-sdd-spec-writer, 02-egm-goldfish-audit, 03-tdd-cycle, 05-drift-control]
estimated_tokens_to_fill: 2000-4000
max_lines: 120
us_id: ola-4-security-sequences
spec_version: 0.1.0
created_by: 01-sdd-spec-writer
created_at: 2026-12-28
status: approved
goldfish_audit: specs/security-isolation-and-sequences.audit.3.md
drift_report: pending
write_scope: []
test_command: ""
---

# Spec — Ola 4: Aislamiento Multi-Compañía, ACL de Wizards y Secuencias (#8, #9, #12)

## 1. [M] User Story
**As a** administrador fiscal multi-compañía de ContaFis,
**I want** que los logs de importación, líneas de conciliación ISLR, validación de facturas en importación de retenciones, los 12 modelos wizard/transientes, el token de digitalización IA y las secuencias de `l10n.retention` respeten estrictamente el aislamiento por compañía, cartera de contador y grupo fiscal,
**So that** ningún usuario sin rol fiscal ni otra compañía pueda leer, operar o emitir documentos fuera de su ámbito.

**Bounded context:** `compliance-clients` (`docs/context/compliance-clients.md`), `retentions` (`docs/context/retentions.md`), `excel-import` (`docs/context/excel-import.md`), `islr-reconciliation` (`docs/context/islr-reconciliation.md`), `ai-assistant` (`docs/context/ai-assistant.md`).

**Out of scope:**
- Cualquier archivo fuera de `addons/l10n_ve_compliance_manager/`.
- Hallazgos de Olas 5–8 (`deploy.yml`, bot Discuss, poda legacy `chat_history`/`api_token`/WebSocket, vistas/N+1/TZ).
- Nuevos modelos, nuevos endpoints HTTP o cambios de vistas XML.

## 2. [M] Acceptance Criteria
- **AC-1** Given `l10n.ve.import.log` con el campo `company_id` (`Many2one('res.company')`, requerido, indexado, default `self.env.company` para filas nuevas y migración automática de filas previas en upgrade Odoo), When `l10n.ve.import.wizard._create_import_log()` crea un log en compañía B, Then `log.company_id == (wizard.company_id or self.env.company)`, y la regla global `rule_l10n_ve_import_log_company` (`[('company_id', 'in', company_ids)]`) impide que un usuario en contexto solo de compañía A lea logs de compañía B.
- **AC-2** Given dos contadores (`l10n_ve_compliance_manager.l10n_ve_compliance_accountant` o `account.group_account_user`) A y B en la misma compañía con clientes asignados distintos y líneas `l10n.ve.islr.reconciliation.line`, When el contador A consulta `l10n.ve.islr.reconciliation.line`, Then solo ve las líneas de su cartera (`rule_l10n_ve_islr_reconciliation_line_accountant`), mientras `base.group_system` ve todas las de sus compañías permitidas (`rule_l10n_ve_islr_reconciliation_line_admin` combinada con la regla global ya existente `rule_l10n_ve_islr_reconciliation_line_company`). Además, en `l10n.ve.import.line._validate_business()` para el literal singular `import_type == 'retention'`, cuando `invoice_ref` no está vacío, la búsqueda delega en `wizard._resolve_many2one('account.move', 'invoice_id', invoice_ref)` (aislado a `wizard.company_id`), rechazando facturas de otra compañía con `"Regla de negocio: factura no encontrada por ref"` y facturas con `move_type != 'in_invoice'` con `"Regla de negocio: la factura debe ser in_invoice"`.
- **AC-3** Given `security/ir.model.access.csv` actualizado para los 12 modelos wizard/transientes (`l10n.ve.obligation.payment.wizard`, `l10n.ve.import.wizard`, `l10n.ve.import.mapping`, `l10n.ve.import.line`, `l10n.ve.cartelera.evidence.wizard`, `l10n.ve.physical.invoice.wizard`, `l10n.ve.regenerate.confirm.wizard`, `l10n.ve.vat.book.export.wizard`, `l10n.ve.copy.calendar.wizard`, `l10n.ve.digitize.wizard`, `l10n.ve.digitize.line`, `l10n.ve.digitize.batch.line`), When un usuario solo con `base.group_user` intenta `create()` en cualquiera de los 12 modelos, Then recibe `AccessError`; usuarios con `l10n_ve_compliance_accountant` o `account.group_account_manager` tienen permisos `1,1,1,1` (y pueden crear registros).
- **AC-4** Given un `l10n.ve.digitize.wizard` con `company_id = company_b` mientras `self.env.company == company_a` (y también el caso `company_id` vacío con fallback a `self.env.company`), When se invoca `_get_assistant_token()`, Then llama `generate_assistant_token(secret, uid=self.env.user.id, company_id=(self.company_id or self.env.company).id)` firmando `company_b.id` (o `company_a.id` en fallback).
- **AC-5** Given `l10n.retention` con `name` default `'Nuevo'` y `@api.model_create_multi def create(vals_list)`, When se crea una `l10n.retention` en una compañía secundaria `company_b` sin `name` (o con `name` vacío/`'Nuevo'`) aunque no exista previamente una `ir.sequence` para `company_b`, Then `create()` garantiza/crea una `ir.sequence` propia de `company_b` (`code='l10n.retention'`, `prefix='RET-%(year)s-'`, `padding=4`, `company_id=company_b.id`) y asigna un código aislado por compañía con formato `RET-YYYY-NNNN` (sin compartir contador con `company_a`); si se pasa un `name` explícito (p. ej. `'RET-MANUAL-001'`), lo conserva intacto.

## 3. [M] Interface Contracts
- **N/A HTTP — contrato interno ORM/XML/CSV** sobre `l10n.ve.import.log`, `l10n.ve.import.wizard`, `l10n.ve.import.line`, `l10n.ve.digitize.wizard`, `l10n.retention`, `security/ir_rule.xml` y `security/ir.model.access.csv`.
- `l10n.ve.import.log.company_id`: `fields.Many2one('res.company', string='Compañía', required=True, index=True, default=lambda self: self.env.company, readonly=True)`. `l10n.ve.import.wizard._create_import_log()` incluye `'company_id': (self.company_id or self.env.company).id`. `security/ir_rule.xml` añade regla global `rule_l10n_ve_import_log_company` sobre `model_l10n_ve_import_log` con `domain_force="[('company_id', 'in', company_ids)]"`.
- `security/ir_rule.xml` conserva la regla global existente `rule_l10n_ve_islr_reconciliation_line_company` (`[('company_id', 'in', company_ids)]`) y añade `rule_l10n_ve_islr_reconciliation_line_accountant` (`[('reconciliation_id.client_id.accountant_id', '=', user.id)]`, grupos `account.group_account_user` + `l10n_ve_compliance_accountant`) y `rule_l10n_ve_islr_reconciliation_line_admin` (`[(1, '=', 1)]`, grupo `base.group_system`).
- `l10n.ve.import.line._validate_business()` para el literal singular `import_type == 'retention'` (etiquetado en prosa como `retentions` en `docs/context/excel-import.md`): si `invoice_ref` está vacío no ejecuta búsqueda; si no está vacío llama al helper existente `wizard._resolve_many2one('account.move', 'invoice_id', invoice_ref)` (busca `account.move` con `company_id == wizard.company_id.id`, `state == 'posted'`, `partner_id != False`, coincidiendo por `name` o `ref`, devolviendo `int` ID o `False`); si devuelve `False`/`None` añade `"Regla de negocio: factura no encontrada por ref"`; si devuelve ID, verifica `self.env['account.move'].browse(resolved_id).move_type == 'in_invoice'` y si difiere añade `"Regla de negocio: la factura debe ser in_invoice"`.
- `security/ir.model.access.csv`: se eliminan todas las filas `base.group_user` de los 12 modelos wizard/transientes de AC-3; cada uno declara exactamente dos filas `1,1,1,1`: `account.group_account_manager` y `l10n_ve_compliance_accountant` (todo usuario sin uno de esos dos grupos —incluidos `base.group_user` o `account.group_account_user` solos— recibe `AccessError`, salvo `SUPERUSER_ID`/`sudo()`).
- `l10n.ve.digitize.wizard._get_assistant_token() -> str`: invoca `generate_assistant_token(secret, uid=self.env.user.id, company_id=(self.company_id or self.env.company).id)` (retorna `''` si falta `secret` o `ValueError`).
- `l10n.retention`: `name` usa `default='Nuevo'`; `@api.model_create_multi def create(self, vals_list)`: para cada `vals`, si `not (vals.get('name') or '').strip() or vals.get('name') == 'Nuevo'` (cubre ausente, `None`, `False`, cadena vacía/espacios o `'Nuevo'`), resuelve `company_id = vals.get('company_id') or self.env.company.id`; busca vía `self.env['ir.sequence'].sudo().search([('code', '=', 'l10n.retention'), ('company_id', '=', company_id)], limit=1)`; si no existe crea una vía `self.env['ir.sequence'].sudo().create({'name': f'Retención ({company_id})', 'code': 'l10n.retention', 'prefix': 'RET-%(year)s-', 'padding': 4, 'number_increment': 1, 'number_next': 1, 'company_id': company_id})`; asigna `vals['name'] = seq.next_by_id()` antes de `super().create(vals_list)`.

## 4. [M] Test Plan (TDD seed)
Todos los tests inician **RED** y viven en `addons/l10n_ve_compliance_manager/tests/`.

| ID | AC | Tipo | Test |
|----|----|------|------|
| T-01 | AC-1 | integration | `test_security_p0.py::test_import_log_company_isolation` |
| T-02 | AC-2 | integration | `test_security_p0.py::test_islr_reconciliation_line_accountant_and_admin_isolation` |
| T-03 | AC-2 | integration | `test_security_p0.py::test_import_line_retention_invoice_company_scoped` |
| T-04 | AC-3 | integration | `test_security_p0.py::test_wizard_models_acl_blocks_base_user_allows_accountant` |
| T-05 | AC-4 | unit | `test_multi_company_digitize.py::test_assistant_token_uses_wizard_company_id_and_fallback` |
| T-06 | AC-5 | integration | `test_multi_company_ux.py::test_retention_sequence_isolated_per_company` |

## 7. [M] Exit Gate
| Gate | Criterion | Result |
|------|-----------|--------|
| G1 | Sección 1 usa formato As-a / I-want / So-that | [x] |
| G2 | Lista de out-of-scope no vacía | [x] |
| G3 | 3–7 ACs, todos testeables | [x] |
| G4 | Cada AC tiene ≥1 test en Sección 4 | [x] |
| G5 | Sección 3 completa o N/A justificado en una línea | [x] |
| G6 | Archivo total ≤ 120 líneas | [x] |
| G7 | Sin secciones añadidas ni reordenadas | [x] |
| G8 | Sección 8 completamente diligenciada | [x] |

## 8. [M] Traceability Metadata
- `us_id`: ola-4-security-sequences
- `spec_version`: 0.1.0
- `created_by`: 01-sdd-spec-writer
- `created_at`: 2026-12-28
- `status`: draft
- `goldfish_audit`: pending
- `drift_report`: pending
- `source_story`: N/A (direct spec authorized by Navigator)
- `contexts`: compliance-clients, retentions, excel-import, islr-reconciliation, ai-assistant
- `verification_gates`: pre-commit, Odoo test suite `0 failed, 0 error(s)`, Playwright E2E
