---
audit: goldfish
version: 0.1.0
spec_id: ola-6-prune-legacy
spec_version_audited: 0.1.0
verdict: audited
effective_verdict: audited
findings_blocking: 0
findings_warning: 7
findings_info: 3
audited_at: 2026-12-28
audited_by: 02-egm-goldfish-audit
audit_round: 2
---

# GOLDFISH AUDIT: ola-6-prune-legacy — Ola 6: Poda de Flujos Legacy (Chat, WebSocket y Código Muerto)

## Verdict

**audited** — 0 blocking, 7 warning, 3 info.

## Blocking findings (0)

None.

## Warnings (7)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| W1 | AMBIGUITY | §2 AC-1 | The assertion that `user_contafis_bot` "permanece operativo" has no measurable criterion distinguishing XML-ID existence, `active=True`, valid `partner_id`, or working Discuss `message_post` routing. |
| W2 | GAP | §2 AC-1, AC-3 / §3 | Multiple deletions mandated in §3 (`scripts/test_digitize_real.py`, `hooks/`, `controllers/`, `'post_init_hook'`, `sequence_l10n_ve_obligation`, `action_l10n_ve_chat_history`, `menu_l10n_ve_chat_history`, the 3 ACL rows, the 3 `ir.rule` rows, and `partner_contafis_bot`) have no corresponding assertion in the `Then` clauses of AC-1 or AC-3 or in §4. |
| W3 | AMBIGUITY | §2 AC-1 / §3 / §1 | The spec does not state whether orphaned PostgreSQL structures and `noupdate="1"` database records on `contea` (`l10n_ve_chat_history`, `res_users.api_token`, `partner_contafis_bot`, `sequence_l10n_ve_obligation`) remain as accepted leftovers after `-u` with no migration script listed in §3. |
| W4 | HIDDEN_ASSUMPTION | §2 AC-2 / `docs/context/ai-assistant.md` | AC-2 assumes Nginx already routes `/websocket` to `odoo:8072`, which is absent from `docs/context/ai-assistant.md`, and treats absence of `models/ir_http.py` as proof that `contafis_bus_port` is no longer injected into `session_info`. |
| W5 | UNTESTABLE | §2 AC-2 / §4 T-04 | The spec does not establish that `npm run test:e2e` fails on browser JS console/page errors or exercises the Discuss/websocket path affected by removing `bus_port.js` and `bus_websocket_port.js`. |
| W6 | CONTRADICTION | §4 (baseline note) | The baseline note states the total test count will decrease by the retired legacy tests plus the new guard tests, inverting the sign of added tests, and provides no numeric baseline to verify an exact count change. |
| W7 | HIDDEN_ASSUMPTION | §2 AC-3 (`Given`) | The precondition checks only that `cartelera_html` and `sequence_l10n_ve_obligation` have no callers in views or reports, leaving unstated whether Python code, server actions, or production code reference `cartelera_html`, `_compute_cartelera_html`, `sequence_l10n_ve_obligation`, or `SENIAT_2026_CALENDAR`. |

## Info (3)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| I1 | CONTRADICTION | Frontmatter / §8 | YAML frontmatter sets `goldfish_audit: specs/prune-legacy-chat-websocket-and-dead-code.audit.1.md`, whereas §8 lists `goldfish_audit: pending`. |
| I2 | GAP | Frontmatter `write_scope` / `docs/context/ai-assistant.md`, `docs/context/compliance-clients.md` | Both context docs still declare symbols removed by this spec (`l10n.ve.chat.history`, `res.users.api_token`, `ir.http.session_info` / `contafis_bus_port`, and HTML de cartelera in `compliance_client.py`), while `write_scope` excludes `docs/context/**`. |
| I3 | AMBIGUITY | §3 / §2 AC-3 | AC-3 refers to deleting directories `hooks/` and `controllers/`, whereas §3 lists only the three files inside them (`hooks/__init__.py`, `hooks/post_init_hook.py`, `controllers/__init__.py`) and does not specify whether `data/ir_sequence.xml` retains other records after removing `sequence_l10n_ve_obligation`. |

## 8. Navigator overrides

None.

## Auditor's note

The deletion contract in §3 is concrete and aligns with `write_scope` and §1 out-of-scope exclusions, leaving zero blocking findings. Warnings focus on incomplete verification coverage of mandated deletions, unstated DB/`noupdate="1"` and Nginx assumptions, and the inverted test-count sign in §4. No files outside the declared inputs were read and the spec file was not modified.
