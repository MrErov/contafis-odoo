---
audit: goldfish
version: 0.1.0
spec_id: ola-1-iva-fisica
spec_version_audited: 0.2.0
verdict: audited
effective_verdict: audited
findings_blocking: 0
findings_warning: 6
findings_info: 6
audited_at: 2026-12-28
audited_by: 02-egm-goldfish-audit
audit_round: 3
---

# GOLDFISH AUDIT: ola-1-iva-fisica — Ola 1: Integridad Fiscal IVA y Factura Física (#1–#4)

## Verdict

**audited** — 0 blocking, 6 warning, 6 info.

## Blocking findings (0)

None.

## Warnings (6)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| W1 | HIDDEN_ASSUMPTION | §3 (`_prepare_from_move()` / `_prepare_book_line_vals()`) | The contract filters `move.retention_ids` only by `state == 'posted'` and sums all posted amounts into `vat_retained` without distinguishing IVA from ISLR or IGTF retentions described in `docs/context/retentions.md`. |
| W2 | HIDDEN_ASSUMPTION | §3 (`_prepare_from_move()` / `action_load_from_book()`) | For multi-rate invoices (`docs/context/vat-book.md`), assigning `vat_retained = sign * sum(posted.mapped('amount'))` per line while `item_66` sums `vat_retained` across all `by_buyer` lines does not specify how retention avoids double-counting across multiple lines of the same move. |
| W3 | HIDDEN_ASSUMPTION | §3 (`action_load_from_book()`) / AC-7 | `action_load_from_book()` sums `base_*` and `vat_*` across all lines in the period without checking `currency_id`, even though AC-7 and §3 store book line amounts in document currency (`move.currency_id`) without converting to `company_id.currency_id`. |
| W4 | CONTRADICTION | AC-6 / §1 / §3 (`action_load_from_book()`) | AC-6 and §3 explicitly require `action_load_from_book()` to zero out `item_20` without restoring it from the previous period, which stands in tension with §1's objective of avoiding discrepancies and manual steps for surplus carry-forward. |
| W5 | CONTRADICTION | §3 (`_get_operation_code()` / `_get_sale_cell_value()`) | `_get_operation_code('non_contrib', 'sale')` returns `'42'`, which `_get_sale_cell_value()` routes to `'Base Imponible (Contrib)'` and `'Impuesto IVA (Contrib)'` rather than the `'(No Contrib)'` columns reserved for `'40'`/`'41'`. |
| W6 | GAP | AC-4 / §3 (`_prepare_from_move()` / `_prepare_book_line_vals()`) | AC-4 requires `invoice_type='03'` on automatic refund lines, whereas §3's contract for `_prepare_from_move()`/`_prepare_book_line_vals()` omits `invoice_type`. |

## Info (6)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| I1 | GAP | Frontmatter (`write_scope`, `test_command`) / §4 | Frontmatter leaves `write_scope: []` and `test_command: ""` empty while §4 refers to allowed files in `tests/` (though §1 bounds changes to `addons/l10n_ve_compliance_manager/` and the context docs list the test command). |
| I2 | AMBIGUITY | §3 (`_get_operation_code`, `_get_operation_code_for_rate`, `_get_tax_operation_code`, `_prepare_from_move`, `_prepare_book_line_vals`) | §3 does not name the owning model or module for these five methods (only `docs/context/vat-book.md` places `_get_operation_code` on `l10n.ve.vat.book.line`). |
| I3 | HIDDEN_ASSUMPTION | §3 (Interface Contracts) | §3 asserts that `models/retention.py` already defines `name`, `currency_id`, `date`, and `state`, which cannot be independently verified from `docs/context/retentions.md` because that doc lists only `company_id`, `partner_id`, `amount`, and `invoice_id`. |
| I4 | HIDDEN_ASSUMPTION | §3 (`action_create_and_post()`) / AC-7 | AC-7 and §3 assert unconditionally that the generated book line reflects `retention_number` and `vat_retained`, implicitly assuming `wizard.company_id` is a VE company despite AC-4 skipping book line creation for non-VE companies. |
| I5 | GAP | §3 (`action_create_and_post()`) | §3 passes `partner_id=partner.id` when creating `l10n.retention` without declaring how `partner` is resolved from the wizard. |
| I6 | HIDDEN_ASSUMPTION | §3 (`_compute_excedente_arrastre()`) | Catching only `ValueError` when parsing `self.period_month` implicitly assumes `period_month` is never `False` or `None` (which would raise `AttributeError`). |

## 8. Navigator overrides

None.

## Auditor's note

All seven acceptance criteria are concrete, testable, and mapped to tests T-01 through T-10 in §4, with internally consistent formulas in AC-2, AC-3, and AC-6. Warnings W1–W5 highlight domain-level assumptions and tensions (retention type filtering, multi-rate retention aggregation, multi-currency summation, `item_20` reset behavior, and `non_contrib` column routing) that the Navigator should confirm against the target codebase expectations.
