---
audit: goldfish
version: 0.1.0
spec_id: ola-2-excel-import
spec_version_audited: 0.1.0
verdict: audited
effective_verdict: audited
findings_blocking: 0
findings_warning: 5
findings_info: 5
audited_at: 2026-12-28
audited_by: 02-egm-goldfish-audit
audit_round: 3
---

# GOLDFISH AUDIT: ola-2-excel-import — Integridad del Motor de Importación Excel (#5, #6, #18a)

## Verdict

**audited** — 0 blocking, 5 warning, 5 info.

## Blocking findings (0)

None.

## Warnings (5)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| W1 | AMBIGUITY | §2 AC-2, AC-3; §3 vs `docs/context/excel-import.md` (`Public interface`) | The spec cites singular `import_type` literals (`'obligation'`, `'document'`, `'client'`, `'retention'`) while `docs/context/excel-import.md` lists them in plural (`obligations`, `documents`, `clients`, `retentions`). |
| W2 | GAP | §2 AC-2(b); §3 (`_validate_business`) | AC-2(b) omits the expected outcome when `amount` is a non-empty string for which `wizard._parse_number(amount)` returns `None`, whereas §3 silently allows it to pass. |
| W3 | AMBIGUITY | §2 AC-6; §3 (`action_import` / `_create_import_log`) | The extraction rule does not explicitly state whether an empty/deleted `Reference` recordset (`bool(line.record_id)` is `False`) or a string with an empty model segment (e.g., `',12'`) is treated as invalid and omitted. |
| W4 | HIDDEN_ASSUMPTION | §3 (`_import_vat_book_line`) | The contract states that both rows of a double-retention purchase perform an upsert on the 7-field unique key without specifying whether `wizard.mode` affects this branch. |
| W5 | GAP | Frontmatter (`write_scope`, `test_command`); §4 | Frontmatter leaves `write_scope: []` and `test_command: ""` empty while §4 cites test basenames without their paths under `addons/l10n_ve_compliance_manager/`. |

## Info (5)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| I1 | CONTRADICTION | Frontmatter (`goldfish_audit`) vs §8 (`goldfish_audit`) | Frontmatter lists `goldfish_audit: specs/excel-import-integrity.audit.2.md` while §8 lists `goldfish_audit: pending`. |
| I2 | AMBIGUITY | §1 (`I want`) vs §2 AC-5 / §4 T-07 | Section 1 mentions reading sheets in `O(n)`, while AC-5 and T-07 only specify using `ws.iter_rows(...)` without `ws[row_idx]` and define no complexity assertion. |
| I3 | AMBIGUITY | §1 (`I want`) vs §2 AC-6 | Section 1 calls for a complete audit log (`record_ids`, `attachment_id`), while AC-6 records only `to_vendor` on double-retention imports due to the single `Reference` field on `l10n.ve.import.line`. |
| I4 | AMBIGUITY | §2 AC-2(a); §3 (`_validate_business`) | The regex `^\d{2}/\d{4}$` accepts month values outside `01`–`12`. |
| I5 | AMBIGUITY | §2 AC-3 vs §4 T-03 | AC-3 includes `action_import()` processing all `N` rows, whereas T-03's name covers only preview truncation and `relation_model` and AC-3 leaves unstated whether `action_validate()` runs between preview and import. |

## 8. Navigator overrides

None.

## Auditor's note

All 7 acceptance criteria have corresponding test entries in §4 and concrete ORM contracts in §3 with no internal contradictions between ACs. Audit was performed strictly against the four pre-loaded inputs with no external file reads and no edits to the spec file.
