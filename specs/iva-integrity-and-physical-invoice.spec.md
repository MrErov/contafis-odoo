---
template: spec
version: 0.1.0
phase: 1
consumed_by: [01-sdd-spec-writer, 02-egm-goldfish-audit, 03-tdd-cycle, 05-drift-control]
estimated_tokens_to_fill: 2000-4000
max_lines: 120
us_id: ola-1-iva-fisica
spec_version: 0.2.0
created_by: 01-sdd-spec-writer
created_at: 2026-12-28
status: approved
goldfish_audit: specs/iva-integrity-and-physical-invoice.audit.3.md
drift_report: pending
write_scope: []
test_command: ""
---

# Spec — Ola 1: Integridad Fiscal IVA y Factura Física (#1–#4)

## 1. [M] User Story
**As a** contador multi-compañía que opera ContaFis en Venezuela,
**I want** que el Libro de Compras/Ventas, la Planilla IVA 99030, la exportación XLSX y la Factura Física Rápida traten correctamente la alícuota reducida 8%, las notas de crédito, el arrastre de excedentes, la moneda y la retención,
**So that** mis declaraciones y libro fiscal reflejen importes reales, sin descuadres ni pasos manuales.

**Bounded context:** `vat-book` (`docs/context/vat-book.md`), `retentions` (`docs/context/retentions.md`).

**Out of scope:**
- Cualquier archivo fuera de `addons/l10n_ve_compliance_manager/`.
- Hallazgos de Olas 2–8 (importador Excel, cartelera, ACL/ir.rule, deploy/CI, bot Discuss, poda legacy).
- Nuevos modelos/campos (incluido `l10n.retention`), endpoints, capas o rediseños de UI.
- Cambios en nombres/orden de headers del export, o en flujos de digitalización IA más allá de `digitized_document_type` existente.

## 2. [M] Acceptance Criteria
- **AC-1** Given `rate_type` y `book_type` (`'purchase'`/`'sale'`), When se invocan `_get_operation_code()`, `_get_operation_code_for_rate()` y `_get_tax_operation_code()`, Then se cumplen las matrices de §3, `_get_tax_operation_code()` delega en `_get_operation_code()` cuando `tax.l10n_ve_tax_type` pertenece a `('general','reduced','additional','no_credit','not_subject','exempt','non_contrib','import')` y en `_get_operation_code_for_rate(tax.amount, book_type)` en cualquier otro caso, con paridad `16↔general`, `8↔reduced`, `>16↔additional` y `<=0↔not_taxed` para ambos `book_type`.
- **AC-2** Given una compra con impuesto real `l10n_ve_tax_type='reduced'` (base `B`, IVA `V`, resto 0), When se genera la línea (`operation_code='333'`) y corre `action_load_from_book()`, Then `item_333 == B`, `item_343 == V`, `item_35 == B`, `item_36 == V`, `item_70 == V`, `item_71 == V`, `item_39 == V`, `item_49 == 0.0` y `item_60 == V` según las fórmulas de §3.
- **AC-3** Given una venta con impuesto real `l10n_ve_tax_type='reduced'`, When se genera su línea, se carga la planilla y se exporta, Then `operation_code='443'`, `item_443 == base_reduced`, `item_453 == vat_reduced` (por lo que `item_46 == base_reduced` e `item_47 == item_49 == vat_reduced`), y en el export de ventas las columnas `Base Imponible (Contrib)`/`Impuesto IVA (Contrib)` usan `base_reduced`/`vat_reduced` para `443` y `base_general`/`vat_general` para `42`/`442` (y `0.0` para otros códigos), sin alterar nombres ni orden de headers.
- **AC-4** Given una compañía VE (`account_fiscal_country_id.code == 'VE'`), When se postea `in_refund` u `out_refund`, Then se crean líneas automáticas con `invoice_type='03'`, `source='odoo_invoice'` y signo negativo (`-1`) en `total_with_vat`, `base_*`, `vat_*` y `vat_retained`; en compañías no-VE no se crean líneas y `_generate_vat_book_line()` retorna `None` sin crear ni borrar líneas. El botón `action_regenerate_vat_book_line` es visible solo para `state='posted'` y los 4 move types; `_generate_vat_book_line()` corre con `with_company(self.company_id)`. `_post()` sincroniza solo los 4 move types en compañías VE.
- **AC-5** Given el wizard `l10n.ve.vat.book.generate` con `period_month` (`YYYY-MM`), When corre `action_load_moves()`, Then `move_ids` incluye solo facturas `state='posted'` del rango `[YYYY-MM-01, siguiente_mes-01)` de `company_id`, respetando `book_type` (`purchase`/`sale`/`both`) y los 4 move types, excluyendo `draft` y `cancel`.
- **AC-6** Given un return con `next_return` del mes siguiente, When `action_load_from_book()` o `action_calculate()` hace que `item_60` suba o caiga a `0.0`, Then `next_return.item_20` se iguala a `self.item_60` (solo si difieren), se ejecutan `next_return._compute_aggregates()` y luego `next_return._compute_excedente_arrastre()` en cascada (termina si no existe `next_return` o si `next_return.item_20 == self.item_60`), capturando solo `ValueError` al parsear `YYYY-MM`. `action_load_from_book()` resetea todos los `item_*` a `0.0` al inicio —incluidos `item_20` y demás campos no-libro, que no se restauran— tanto con libro lleno como vacío; luego (en ambos casos) ejecuta `_compute_aggregates()`, `_compute_excedente_arrastre()`, fija `state='loaded'` y retorna `True`.
- **AC-7** Given `l10n.ve.physical.invoice.wizard` (`type` existente en `'purchase'|'sale'`, `retention_vat` monto monetario absoluto en `wizard.currency_id`), When corre `action_create_and_post()`, Then: `account.move.currency_id == wizard.currency_id` y todos los importes monetarios del move, del libro (`base_*`, `vat_*`, `total_with_vat`, `vat_retained`) y de `l10n.retention.amount` quedan en `wizard.currency_id` (moneda del documento, sin convertir a `company_id.currency_id`); si cualquier base gravada (`base_general`, `base_reduced`, `base_additional`, `base_no_credit`) es `> 0` y no existe `account.tax` con `l10n_ve_tax_type` correspondiente, `type_tax_use == wizard.type` y `company_id == wizard.company_id.id`, lanza `ValidationError` en español con el mensaje `"Falta el impuesto de IVA %s para la compañía %s"` donde el primer `%s` es `general 16%` / `reducido 8%` / `adicional` / `sin crédito fiscal` según la base faltante (si faltan varias, la primera en el orden `base_general`, `base_reduced`, `base_additional`, `base_no_credit`) y el segundo es `wizard.company_id.name`; `retention_vat < 0` lanza `ValidationError`; si `type == 'purchase'` y `retention_vat > 0`, crea `l10n.retention` en `state='posted'` antes de `action_post()` con `amount = wizard.retention_vat`, `currency_id = wizard.currency_id.id`, `name = wizard.retention_number.strip()` (omitido si vacío → secuencia `l10n.retention`), `invoice_id`, `partner_id`, `date = invoice_date` y `company_id`, y la línea del libro refleja `retention_number` y `vat_retained == wizard.retention_vat`; con `type == 'sale'` o `retention_vat == 0` no crea retención.

## 3. [M] Interface Contracts
- **N/A HTTP — contrato interno ORM** sobre modelos existentes `l10n.ve.vat.book.line` (campos existentes `retention_number`, `vat_retained`, `operation_code`, `base_*`, `vat_*`), `l10n.ve.vat.return`, `l10n.ve.vat.book.export.wizard`, `l10n.ve.vat.book.generate`, `account.move`, `l10n.retention` (el modelo existente `models/retention.py` ya define `name` Char requerido con default de secuencia `l10n.retention`, `amount` Monetary, `currency_id`, `invoice_id`, `partner_id`, `date`, `company_id` y `state` Selection `draft|posted|cancel`; la lista de `docs/context/retentions.md` es solo un subconjunto) y `l10n.ve.physical.invoice.wizard` (`type` Selection `'purchase'|'sale'`, `retention_vat` Monetary absoluto en `currency_id`); sin modelos, campos ni endpoints nuevos.
- `_get_operation_code(rate_type, book_type) -> str`: en `purchase`: `import→31`, `general→33`, `reduced→333`, `additional→332`, resto (`no_credit|not_subject|exempt|non_contrib` o cualquier otro)→`30`; en `sale`: `general|non_contrib→42`, `reduced→443`, `additional→442`, resto (`import|no_credit|not_subject|exempt` o cualquier otro)→`40`.
- `_get_operation_code_for_rate(rate, book_type) -> str`: en `sale`: `rate == 16→42`, `rate == 8→443`, `rate > 16→442`, demás→`40`; en `purchase`: `rate == 16→33`, `rate == 8→333`, `rate > 16→332`, demás→`30`.
- `_get_tax_operation_code(tax, book_type) -> str`: si `tax.l10n_ve_tax_type` está en `('general','reduced','additional','no_credit','not_subject','exempt','non_contrib','import')` retorna `_get_operation_code(tax.l10n_ve_tax_type, book_type)`; en cualquier otro caso retorna `_get_operation_code_for_rate(tax.amount, book_type)`. Paridad exigida: para cada impuesto delegado el resultado es idéntico a `_get_operation_code(tax.l10n_ve_tax_type, book_type)` y para el resto a `_get_operation_code_for_rate(tax.amount, book_type)`; además `16↔general`, `8↔reduced`, `>16↔additional` y `<=0↔not_taxed` producen el mismo código en ambos book types.
- `l10n.ve.vat.return.action_load_from_book() -> bool`: `self.ensure_one()`; `self = self.with_company(self.company_id)`; `lines = self.env['l10n.ve.vat.book.line'].search([('period_month', '=', self.period_month), ('company_id', '=', self.company_id.id)])` (incluye ambos `book_type` para la compañía y período; sin filtro adicional). Siempre, antes de ramificar, resetea todos los campos `item_*` a `0.0` (incluidos `item_20`, `item_21`, `item_37`, `item_38`, `item_48`, `item_80`, `item_81`, `item_82` y agregados; no restaura importes previos ni campos no-libro).
- En `action_load_from_book()`, si `lines` no está vacío, acumula con `sign = 1` (los importes de la línea ya llevan signo): `purchase`: `30→item_30 += base_no_credit + base_not_subject + base_not_taxed`; `31→item_31 += base_import_16, item_32 += vat_import_16`; `33→item_33 += base_general, item_34 += vat_general`; `332→item_332 += base_general, item_342 += vat_general`; `333→item_333 += base_reduced, item_343 += vat_reduced`.
- En `action_load_from_book()`, `sale`: `40→item_40 += base_not_subject + base_not_taxed`; `41→item_41 += base_not_taxed`; `42→item_42 += base_general, item_43 += vat_general`; `442→item_442 += base_general, item_452 += vat_general`; `443→item_443 += base_reduced, item_453 += vat_reduced`; además `item_66 = sum(lines.filtered(lambda l: l.retention_direction == 'by_buyer').mapped('vat_retained'))`. Con líneas o sin ellas, a continuación ejecuta `_compute_aggregates()`, `_compute_excedente_arrastre()`, fija `state = 'loaded'` y retorna `True`.
- `_compute_aggregates()`: `item_46 = item_40+item_41+item_42+item_442+item_443`; `item_47 = item_43+item_452+item_453`; `item_49 = item_47+item_48-item_80`; `item_35 = item_30+item_31+item_312+item_313+item_33+item_332+item_333`; `item_36 = item_32+item_322+item_323+item_34+item_342+item_343`; `item_70 = item_36`; `item_71 = item_70+item_37`; `item_39 = item_71+item_20-item_21-item_81+item_38-item_82`.
- `_compute_excedente_arrastre()`: `excedente = self.item_39 - self.item_49`; `item_60 = max(0.0, excedente)`; `item_53 = abs(excedente) if excedente < 0 else 0.0`. Parsea `self.period_month` (`YYYY-MM`) dentro de `try/except ValueError: return` (solo `ValueError`; no captura otros errores); `next_period = f'{year+1}-01'` si `month == 12` si no `f'{year}-{month+1:02d}'`. `next_return = self.env['l10n.ve.vat.return'].search([('company_id', '=', self.company_id.id), ('period_month', '=', next_period)], limit=1)` (cero coincidencias → sin cascada; duplicados imposibles por `UNIQUE(company_id, period_month)`). Si `next_return` existe y `next_return.item_20 != self.item_60`: asigna `next_return.item_20 = self.item_60`, llama `next_return._compute_aggregates()` y luego `next_return._compute_excedente_arrastre()`.
- `l10n.ve.vat.return.action_calculate() -> bool`: `self.ensure_one()`; `self = self.with_company(self.company_id)`; ejecuta `_compute_aggregates()` y `_compute_excedente_arrastre()`; fija `state = 'calculated'`; retorna `True`.
- `l10n.ve.vat.book.export.wizard._get_sale_cell_value(line, header) -> float`: header `'Base Imponible (Contrib)'`: `operation_code == '443'`→`line.base_reduced or 0.0`, `operation_code in ('42','442')`→`line.base_general or 0.0`, cualquier otro→`0.0`; header `'Impuesto IVA (Contrib)'`: `'443'`→`line.vat_reduced or 0.0`, `'42'|'442'`→`line.vat_general or 0.0`, cualquier otro→`0.0`; `'Base Imponible (No Contrib)'`/`'Impuesto IVA (No Contrib)'` conservan `40|41` con `base_general`/`vat_general`; demás headers y su orden intactos.
- `account.move._post()`: tras `super()._post(soft)`, sincroniza solo movimientos con `move_type in ('in_invoice','out_invoice','in_refund','out_refund')` y `company_id.account_fiscal_country_id.code == 'VE'`, llamando `move._generate_vat_book_line()`.
- `account.move._generate_vat_book_line(force=False) -> dict|None`: `self.ensure_one()`; `self = self.with_company(self.company_id)`; si `self.company_id.account_fiscal_country_id.code != 'VE'` retorna `None` sin borrar ni crear líneas (aplica a sincronización automática y regeneración manual). En compañía VE conserva la guarda de líneas `source='odoo_invoice'` editadas manualmente (`is_manually_modified=True`, retorna acción del wizard de confirmación si `not force`) y, si no hay guarda o `force=True`, borra las `source='odoo_invoice'` del move y crea las de `_prepare_from_move(self)` con `account_move_id=self.id` y `source='odoo_invoice'`; retorna `None` al completar.
- `account.move.action_regenerate_vat_book_line()`: `self.ensure_one()`; si `state != 'posted'` lanza `UserError`; delega en `_generate_vat_book_line()` (con el skip non-VE de §3); el botón XML usa `invisible="state != 'posted' or move_type not in ['in_invoice','out_invoice','in_refund','out_refund']"`.
- `_prepare_from_move()` / `_prepare_book_line_vals()`: `sign = -1` para `in_refund`/`out_refund` y `+1` para el resto; `posted = move.retention_ids.filtered(lambda r: r.state == 'posted')` (relación `account.move.retention_ids` One2many `l10n.retention.invoice_id`; excluye `draft` y `cancel`); si `posted`: `retention_number = ', '.join(posted.mapped('name'))` y `vat_retained = sign * sum(posted.mapped('amount'))`; si no: `retention_number = False` y `vat_retained = 0.0`. Los importes `base_*`/`vat_*`/`total_with_vat`/`vat_retained` se guardan en la moneda del documento (`move.currency_id`), sin convertir a `company_id.currency_id`.
- `l10n.ve.vat.book.generate.action_load_moves()`: `self.ensure_one()`; `self = self.with_company(self.company_id)`; filtra `company_id == self.company_id.id`, `state == 'posted'` (excluye `draft` y `cancel`), `move_type in ('in_invoice','out_invoice','in_refund','out_refund')`; si `book_type == 'purchase'` restringe a `('in_invoice','in_refund')` y si `book_type == 'sale'` a `('out_invoice','out_refund')`; `invoice_date` en `[date_from, date_to)` con `date_from` = día 1 de `period_month` (`YYYY-MM`) y `date_to` = día 1 del mes siguiente (`month==12` → `year+1-01-01`); `period_month` inválido lanza `UserError`; escribe `move_ids`, `state='preview'` y retorna acción `ir.actions.act_window` form del wizard.
- `l10n.ve.physical.invoice.wizard.action_create_and_post() -> dict`: `self.ensure_one()`; `self = self.with_company(self.company_id)`; construye líneas con `_build_move_lines_from_bases()` antes de `account.move.create()`, y en `_get_taxes_for_bases()` valida cada base gravada `> 0` en orden `base_general`, `base_reduced`, `base_additional`, `base_no_credit`: busca `account.tax` con `l10n_ve_tax_type` (`general|reduced|additional|no_credit`), `type_tax_use == self.type` y `company_id == self.company_id.id`; si falta lanza `ValidationError("Falta el impuesto de IVA %s para la compañía %s" % (tipo, self.company_id.name))` con `tipo` = `general 16%` / `reducido 8%` / `adicional` / `sin crédito fiscal` según la base. Si `self.retention_vat < 0` lanza `ValidationError`.
- En `action_create_and_post()`, `account.move.create()` recibe `'currency_id': self.currency_id.id`; los importes de bases/IVA del wizard se ingresan y persisten en `self.currency_id` (moneda del documento), y `_prepare_from_move()`/`_prepare_book_line_vals()` no convierten a `company_id.currency_id`. Para `type == 'purchase'` y `(self.retention_vat or 0.0) > 0`, crea `l10n.retention` con `self.env['l10n.retention'].with_company(self.company_id)` antes de `move.action_post()` con `amount=self.retention_vat`, `currency_id=self.currency_id.id`, `invoice_id=move.id`, `partner_id=partner.id`, `date=self.invoice_date`, `company_id=self.company_id.id`, `state='posted'`, y `name` solo si `(self.retention_number or '').strip()` no está vacío (si está vacío se omite `name` para usar la secuencia `l10n.retention` de la compañía); luego llama `move.action_post()` y retorna la acción form del move. Con `type == 'sale'` o `retention_vat == 0` no crea retención; la línea del libro generada en `_post()` refleja `retention_number` y `vat_retained == self.retention_vat`.

## 4. [M] Test Plan (TDD seed)
Todos los tests inician **RED** y viven en los archivos permitidos de `tests/`.

| ID | AC | Tipo | Test |
|----|----|------|------|
| T-01 | AC-1 | unit | `test_vat_book_line_sync.py::test_operation_code_matrix` |
| T-02 | AC-1 | unit | `test_vat_book_line_sync.py::test_tax_operation_code_additional_parity` |
| T-03 | AC-2 | integration | `test_vat_return.py::test_purchase_reduced_8_items` |
| T-04 | AC-3 | integration | `test_vat_return.py::test_sale_reduced_8_items` |
| T-05 | AC-3 | unit | `test_vat_book_export.py::test_sale_export_reduced_and_general_columns` |
| T-06 | AC-4 | integration | `test_vat_book_line_sync.py::test_refunds_auto_book_lines_and_view_button` |
| T-07 | AC-4 | integration | `test_vat_book_line_sync.py::test_generate_vat_book_line_company_isolation_and_non_ve_skip` |
| T-08 | AC-5 | integration | `test_vat_book_generate.py::test_load_moves_excludes_draft_and_cancel` |
| T-09 | AC-6 | integration | `test_vat_return.py::test_excedente_cascade_and_empty_and_non_empty_reload` |
| T-10 | AC-7 | integration | `test_physical_invoice_wizard.py::test_currency_tax_validation_and_retention` |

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
- `us_id`: ola-1-iva-fisica
- `spec_version`: 0.2.0
- `created_by`: 01-sdd-spec-writer (phase 1a)
- `created_at`: 2026-12-28
- `status`: draft
- `goldfish_audit`: specs/iva-integrity-and-physical-invoice.audit.2.md
- `drift_report`: pending
- `source_story`: `.poseidon/stories/ola-1-story.md`
- `contexts`: vat-book, retentions
- `verification_gates`: pre-commit, Odoo test suite `0 failed, 0 error(s)`
