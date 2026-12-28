---
template: spec
version: 0.1.0
phase: 1
consumed_by: [01-sdd-spec-writer, 02-egm-goldfish-audit, 03-tdd-cycle, 05-drift-control]
estimated_tokens_to_fill: 2000-4000
max_lines: 120
us_id: ola-2-excel-import
spec_version: 0.1.0
created_by: 01-sdd-spec-writer
created_at: 2026-12-28
status: approved
goldfish_audit: specs/excel-import-integrity.audit.3.md
drift_report: pending
write_scope: []
test_command: ""
---

# Spec — Ola 2: Integridad del Motor de Importación Excel (#5, #6, #18a)

## 1. [M] User Story
**As a** contador multi-compañía que migra libros de compras/ventas y catálogos desde Excel en ContaFis,
**I want** que el motor de importación valide realmente las filas en 3 niveles sin truncar archivos mayores al límite de vista previa, importe notas de crédito negativas y dobles retenciones sin duplicar bases/IVAs, registre el log de auditoría completo (`record_ids`, `attachment_id`), lea hojas en `O(n)` y proteja `l10n.ve.vat.book.line` frente a borrado en cascada,
**So that** ninguna importación descarte filas, duplique crédito fiscal en la Planilla IVA 99030 ni pierda líneas persistidas o trazabilidad.

**Bounded context:** `excel-import` (`docs/context/excel-import.md`), `vat-book` (`docs/context/vat-book.md`).

**Out of scope:**
- Cualquier archivo fuera de `addons/l10n_ve_compliance_manager/`.
- Hallazgos de Olas 3–8 (`cartelera_evidence`, `company_id`/`ir.rule` en `import.log`, ACL de wizards, `deploy.yml`, bot Discuss, poda legacy).
- Nuevos modelos, nuevos campos persistentes, nuevos endpoints HTTP, cambios de vistas XML o refactor cosmético de archivos que rompa la API pública de `l10n.ve.import.wizard`.

## 2. [M] Acceptance Criteria
- **AC-1** Given un `l10n.ve.import.wizard` con líneas en `state in ('draft', 'validated')` (válidas e inválidas en sintaxis, referencia o negocio; las ya en `'error'` no se re-evalúan), When se invoca `action_validate()`, Then cada línea ejecuta en cortocircuito `_validate_syntax()` → `_validate_reference()` → `_validate_business()`; cada validador retorna `True` si pasa o escribe `state='error'` + `error_msg` y retorna `False` si falla; solo si los 3 retornan `True` la línea queda en `state='validated'` con `error_msg=False`; si alguno falla se detiene la evaluación de esa línea preservando su `state='error'` y `error_msg`; el wizard pasa a `state='validating'` y `_validate_line()` ya no existe.
- **AC-2** Given una `l10n.ve.import.line` en `_validate_business()` (usando los literales existentes de `import_type`: `'obligation'`, `'document'`, `'client'`, `'retention'`): (a) para `'obligation'` con `periodicity='anual'`, `period='2026'` pasa y `'08/2026'` falla con `"Regla de negocio: period anual debe ser YYYY"`; con otra o sin `periodicity`, `'08/2026'` pasa y `'2026'` falla con `"Regla de negocio: period debe tener formato MM/YYYY"`; (b) para `'obligation'` y `'retention'`, `amount` (string VE/US o numérico) se convierte con `wizard._parse_number(amount)` (retorna `float|None`) sin `TypeError`: si `parsed is not None and parsed <= 0` falla con `"Regla de negocio: amount debe ser > 0"`, si `parsed > 0` pasa.
- **AC-3** Given un Excel genérico (`import_type in ('obligation', 'document', 'client', 'retention')`) con `N > limit` (`limit = preview_limit or 50`) filas no vacías y columnas `selection` y `many2one`, When corren `action_load_file()` y `action_preview()`, Then en `l10n.ve.import.mapping` solo `field_type == 'many2one'` recibe `relation_model` no vacío (`''` para `selection` u otros), `action_preview()` crea las `N` líneas en `line_ids` (1-based `row_index = 1..N`) sin truncar en `limit`, fija `preview_exceeded = (N > limit)` y `action_import()` procesa las `N` filas.
- **AC-4** Given una fila de compra (`book_type='purchase'`) en `_import_vat_book_line()` con `vat_retained_vendor > 0` y `vat_retained_third > 0`, When se importa, Then se crean/actualizan 2 `l10n.ve.vat.book.line` (distinguidas en la clave única por `retention_direction`): la `to_vendor` conserva sus bases, IVAs, `anticipo_import`, `total_with_vat`, `vat_retained == vendor_ret` y `retention_direction='to_vendor'`; la `to_third` fija en `0.0` los 11 importes fiscales (`total_with_vat`, `base_general`, `vat_general`, `base_import_16`, `vat_import_16`, `anticipo_import`, `base_reduced`, `vat_reduced`, `base_no_credit`, `base_not_subject`, `base_not_taxed`) y conserva `vat_retained == third_ret` y `retention_direction='to_third'`, evitando duplicar `item_33`/`item_34`/`item_35`/`item_36` en `l10n.ve.vat.return`.
- **AC-5** Given un Excel de libro IVA (compras o ventas) con una nota de crédito de montos negativos (p. ej. `base_general = -1000.0`, `vat_general = -160.0` o `base_reduced = -500.0`), When corren `_parse_vat_book_excel()` y `action_import()`, Then las 8 banderas de tasa evalúan `!= 0` (en vez de `> 0`) sobre sus claves exactas de `row_data` (`base_general`, `base_reduced`, `base_import_16`, `base_general_non_contrib`, `base_general_contrib`, `base_not_subject`, `base_no_credit`, `base_not_taxed`), preservando el signo negativo en la `l10n.ve.vat.book.line` creada, y la lectura del worksheet usa `ws.iter_rows(...)` sin indexación `ws[row_idx]`.
- **AC-6** Given una importación en `action_import()` con filas `imported`/`updated`, When `action_import()` construye `records_created` y llama `_create_import_log(success_count, error_count, skipped_count, records_created)`, Then `l10n.ve.import.log.record_ids` guarda una lista JSON `[{"model": <str>, "id": <int>, "name": <str>}, ...]` con una entrada por cada `l10n.ve.import.line` en `state in ('imported', 'updated')` cuyo `line.record_id` sea válido (recordset `Reference` → `(line.record_id._name, line.record_id.id)`, o string `'model,id'` con ID entero positivo; cadenas malformadas se omiten sin excepción), usando en ambos casos `"name": line.record_name or ''` (en doble retención `line.record_id` apunta al primer registro creado/actualizado: `to_vendor`), `wizard.attachment_id == log.attachment_id`, y `log.attachment_id` tiene `res_model='l10n.ve.import.log'` y `res_id == log.id`.
- **AC-7** Given un `l10n.ve.vat.book.generate` vinculado por `wizard_id` a líneas `l10n.ve.vat.book.line`, When se ejecuta `wizard.unlink()`, Then las `l10n.ve.vat.book.line` sobreviven con `wizard_id == False` (`ondelete='set null'`), y `VatBookGenerate.__dict__` (modelo `models.Model`) no define `_transient_max_count` ni `_transient_max_hours`.

## 3. [M] Interface Contracts
- **N/A HTTP — contrato interno ORM** sobre modelos existentes `l10n.ve.import.wizard` (`import_type` Selection con literales singulares `'obligation'`, `'document'`, `'client'`, `'retention'`, más `'cartelera'`, `'vat_book_purchase'`, `'vat_book_sale'`, `'vat_book_both'`, `'islr_conciliation'`; campos `file`, `mapping_ids`, `line_ids`, `preview_limit`, `preview_exceeded`, `attachment_id`, `state`, `mode`, `company_id`, `period_month`), `l10n.ve.import.mapping`, `l10n.ve.import.line` (`record_id` Reference único), `l10n.ve.import.log` (`record_ids`, `attachment_id`), `l10n.ve.vat.book.line` (`wizard_id`) y `l10n.ve.vat.book.generate`; sin modelos, campos ni endpoints nuevos.
- `l10n.ve.import.wizard.action_validate() -> dict`: `self.ensure_one()`; `self = self.with_company(self.company_id)`; sobre `self.line_ids.filtered(lambda l: l.state in ('draft', 'validated'))`, ejecuta en cortocircuito `if line._validate_syntax() and line._validate_reference() and line._validate_business(): line.write({'state': 'validated', 'error_msg': False})`; cada validador existente (`_validate_syntax`, `_validate_reference`, `_validate_business`) retorna `True` al pasar o escribe `{'state': 'error', 'error_msg': ...}` y retorna `False` al fallar; fija `self.state = 'validating'` y retorna acción form del wizard. Se elimina `_validate_line()`.
- `l10n.ve.import.line._validate_business() -> bool`: para `obligation`: `is_annual = (data.get('periodicity') == 'anual')`; si `period`: valida `^\d{4}$` cuando `is_annual` (error `"Regla de negocio: period anual debe ser YYYY"`), si no `^\d{2}/\d{4}$` (error `"Regla de negocio: period debe tener formato MM/YYYY"`). Para `obligation` y `retention`: si `amount not in (None, '')`, `parsed = wizard._parse_number(amount)`; si `parsed is not None and parsed <= 0`, añade `"Regla de negocio: amount debe ser > 0"`. Si hay errores escribe `{'state': 'error', 'error_msg': '; '.join(errors)}` y retorna `False`; si no retorna `True`.
- `l10n.ve.import.wizard.action_load_file() -> dict`: cada `match_field` de `_get_import_templates()` es tupla `(field_name, field_type, label, required[, extra])`; asigna `'relation_model': match_field[4] if (match_field and match_field[1] == 'many2one' and len(match_field) > 4) else ''`.
- `l10n.ve.import.wizard.action_preview() -> dict`: `limit = self.preview_limit or 50`; en rama genérica itera `ws.iter_rows(min_row=2, values_only=True)` sin `break`, omite filas totalmente vacías, asigna `row_index = row_count + 1` y luego incrementa `row_count += 1`; lanza `UserError` si `row_count == 0`; fija `self.preview_exceeded = (row_count > limit)`.
- `l10n.ve.import.wizard._import_vat_book_line(line) -> str`: en `book_type == 'purchase'` con `vendor_ret > 0 and third_ret > 0`, `lines_to_create` contiene primero `base_vals` (`retention_direction='to_vendor'`, `vat_retained=vendor_ret`) y segundo `third_vals = base_vals.copy()` con los 11 campos fiscales de AC-4 en `0.0`, `vat_retained=third_ret` y `retention_direction='to_third'`; cada elemento hace upsert por la clave única de 7 campos `(partner_id, invoice_number, control_number, period_month, company_id, operation_code, retention_direction)` y actualiza `line.record_id`, `line.record_name` y el valor de retorno (`'created'`/`'updated'`) usando el primer registro (`to_vendor`, `records_created[0]`).
- `l10n.ve.import.wizard._parse_vat_book_excel(ws=None, book_type=None) -> int`: recorre filas de encabezado (`min_row=1, max_row=header_row_idx`) y de datos (`min_row=data_start_row, max_row=max_data_row`) vía `ws.iter_rows(..., values_only=True)` sin `ws[row_idx]`; las 8 banderas `has_*` usan `(row_data.get(key) or 0) != 0` para las 8 claves enumeradas en AC-5.
- `l10n.ve.import.wizard.action_import() -> dict` y `_create_import_log(success_count, error_count, skipped_count, records_created)`: `action_import()` construye `records_created: list[dict]` recorriendo `self.line_ids.filtered(lambda l: l.state in ('imported', 'updated'))`: si `line.record_id` es recordset extrae `(line.record_id._name, line.record_id.id)`, si es `str` con `','` y entero `> 0` extrae `(model, int(id))` (malformados se omiten sin excepción) y añade `{'model': model_name, 'id': rec_id, 'name': line.record_name or ''}`; `_create_import_log` persiste `record_ids = json.dumps(records_created)` en `log = self.env['l10n.ve.import.log'].create(...)`, crea `attachment` (`res_model='l10n.ve.import.log'`), escribe `attachment.res_id = log.id` y `self.attachment_id = attachment.id`.
- `l10n.ve.vat.book.line.wizard_id`: `fields.Many2one('l10n.ve.vat.book.generate', ..., ondelete='set null')`; `l10n.ve.vat.book.generate` elimina `_transient_max_count` y `_transient_max_hours` del cuerpo de clase.

## 4. [M] Test Plan (TDD seed)
Todos los tests inician **RED** y viven en los archivos permitidos de `tests/`.

| ID | AC | Tipo | Test |
|----|----|------|------|
| T-01 | AC-1 | integration | `test_import_wizard.py::test_action_validate_runs_three_level_pipeline` |
| T-02 | AC-2 | unit | `test_import_wizard.py::test_validate_business_annual_period_and_string_amount` |
| T-03 | AC-3 | integration | `test_import_wizard.py::test_preview_no_truncation_and_selection_relation_model` |
| T-04 | AC-4 | integration | `test_import_vat_book.py::test_double_retention_does_not_duplicate_bases_or_vat` |
| T-05 | AC-5 | integration | `test_import_vat_book.py::test_import_vat_book_negative_credit_note` |
| T-06 | AC-6 | integration | `test_import_wizard.py::test_import_log_populates_record_ids_and_wizard_attachment` |
| T-07 | AC-5 | unit | `test_import_vat_book.py::test_parse_vat_book_excel_linear_iter_rows` |
| T-08 | AC-7 | integration | `test_vat_book_generate.py::test_unlink_generate_wizard_keeps_vat_book_lines` |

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
- `us_id`: ola-2-excel-import
- `spec_version`: 0.1.0
- `created_by`: 01-sdd-spec-writer
- `created_at`: 2026-12-28
- `status`: draft
- `goldfish_audit`: pending
- `drift_report`: pending
- `source_story`: `.poseidon/stories/ola-2-story.md`
- `contexts`: excel-import, vat-book
- `verification_gates`: pre-commit, Odoo test suite `0 failed, 0 error(s)`
