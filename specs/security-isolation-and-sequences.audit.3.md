---
audit: goldfish
version: 0.1.0
spec_id: ola-4-security-sequences
spec_version_audited: 0.1.0
verdict: audited
effective_verdict: audited
findings_blocking: 0
findings_warning: 9
findings_info: 4
audited_at: 2026-12-28
audited_by: 02-egm-goldfish-audit
audit_round: 3
---

# GOLDFISH AUDIT: ola-4-security-sequences — Ola 4: Aislamiento Multi-Compañía, ACL de Wizards y Secuencias (#8, #9, #12)

## Verdict

**audited** — 0 blocking, 9 warning, 4 info.

## Blocking findings (0)

None.

## Warnings (9)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| W1 | GAP | §1 Bounded context, §2 AC-3, §8 contexts | Five of the twelve wizards listed in AC-3 (`l10n.ve.obligation.payment.wizard`, `l10n.ve.cartelera.evidence.wizard`, `l10n.ve.regenerate.confirm.wizard`, `l10n.ve.vat.book.export.wizard`, `l10n.ve.copy.calendar.wizard`) belong to contexts (`fiscal-calendar`, `cartelera-fiscal`, `vat-book` named in `docs/context/excel-import.md`) that are absent from §1 Bounded context and §8 `contexts`. |
| W2 | HIDDEN_ASSUMPTION | §2 AC-1, §3, §4 T-01 | AC-1 requires automatic migration of pre-existing `l10n.ve.import.log` rows during upgrade, yet §3 defines only `default=lambda self: self.env.company` (which assigns all legacy rows to the upgrade environment's company without specifying per-company backfill rules) and T-01 does not test migration of pre-existing rows. |
| W3 | HIDDEN_ASSUMPTION | §2 AC-2, §2 AC-3, §3 | AC-2 grants unrestricted company-scoped read access on `l10n.ve.islr.reconciliation.line` only to `base.group_system` (leaving `account.group_account_manager` restricted via implied `account.group_account_user` to `accountant_id == user.id`), whereas AC-3 grants wizard ACL `1,1,1,1` only to `account.group_account_manager` and `l10n_ve_compliance_accountant` (excluding `base.group_system` unless it also holds one of those groups). |
| W4 | AMBIGUITY | §2 AC-2, §3, §4 T-03 | AC-2 states that `invoice_ref` rejection with `"Regla de negocio: factura no encontrada por ref"` applies to cross-company invoices, while §3 notes that `wizard._resolve_many2one` also filters `state == 'posted'` and `partner_id != False`, meaning draft or partnerless invoices in the same company trigger the same error without that rule appearing in AC-2. |
| W5 | GAP | Frontmatter (write_scope, test_command) | The frontmatter leaves `write_scope: []` and `test_command: ""` empty even though §3 identifies concrete target files and §4 enumerates concrete Odoo test targets. |
| W6 | GAP | §2 AC-4, §3, §4 T-05 | Section 3 specifies returning `''` when `secret` is missing or `ValueError` is raised without naming the source of `secret` (referenced as `l10n_ve_chat.auth_token` in `docs/context/ai-assistant.md`), and neither AC-4 nor T-05 covers that branch. |
| W7 | HIDDEN_ASSUMPTION | §1 User Story, §2 AC-4, §3 | AC-4 signs `(self.company_id or self.env.company).id` on `l10n.ve.digitize.wizard` without stating or testing whether the wizard rejects a `company_id` outside `self.env.user.company_ids`, leaving an unverified gap against §1's claim that no user may operate outside their company scope. |
| W8 | HIDDEN_ASSUMPTION | §2 AC-5, §3, docs/context/retentions.md | Section 3 searches `ir.sequence` strictly with `('company_id', '=', company_id)` and creates a new sequence at `number_next=1` when absent, without stating what happens if an existing company previously numbered retentions via a shared sequence with `company_id=False` (risking counter reset and duplicate `RET-YYYY-0001` codes). |
| W9 | HIDDEN_ASSUMPTION | §2 AC-5, §3 | Dynamic creation of `ir.sequence` records in `l10n.retention.create()` specifies no uniqueness constraint or lock on `(code, company_id)`, so concurrent calls for a new secondary company in multi-worker mode (`--workers=2` in `docs/context/ai-assistant.md`) can create duplicate sequences. |

## Info (4)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| I1 | AMBIGUITY | §2 AC-2, §3, docs/context/excel-import.md | The spec uses the singular literal `import_type == 'retention'` while `docs/context/excel-import.md` labels the import type `retentions` (plural), a vocabulary discrepancy acknowledged in §3. |
| I2 | GAP | §2 AC-2, §3, §4 T-03 | AC-2 defines only the two rejection outcomes for non-empty `invoice_ref` and omits both the acceptance outcome for a valid posted `in_invoice` in `wizard.company_id` and whitespace-only `invoice_ref` handling. |
| I3 | AMBIGUITY | §3 (l10n.retention) | Resolving `vals.get('company_id') or self.env.company.id` ignores `default_company_id` in context for direct ORM `create()` calls without an explicit `company_id` key, and `vals.get('name') == 'Nuevo'` does not match `'Nuevo'` with surrounding whitespace. |
| I4 | CONTRADICTION | Frontmatter, §8 Traceability Metadata | Frontmatter records `goldfish_audit: specs/security-isolation-and-sequences.audit.2.md` while §8 still records `goldfish_audit: pending`. |

## 8. Navigator overrides

None.

## Auditor's note

All 5 ACs map to explicit tests in §4 and have concrete ORM/XML/CSV contracts in §3 with zero blocking gaps. The 9 warnings record unstated assumptions around legacy log backfill, role asymmetry, implicit `_resolve_many2one` filters, missing wizard contexts, empty frontmatter execution metadata, and dynamic sequence edge cases.
