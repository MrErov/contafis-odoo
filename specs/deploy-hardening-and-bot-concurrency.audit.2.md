---
audit: goldfish
version: 0.1.0
spec_id: ola-5-deploy-and-bot-async
spec_version_audited: 0.1.0
verdict: audited
effective_verdict: audited
findings_blocking: 0
findings_warning: 7
findings_info: 5
audited_at: 2026-12-28
audited_by: 02-egm-goldfish-audit
audit_round: 2
---

# GOLDFISH AUDIT: ola-5-deploy-and-bot-async — Ola 5: Hardening de CD/CI y Concurrencia del Bot Discuss (#10, #11)

## Verdict

**audited** — 0 blocking, 7 warning, 5 info.

## Blocking findings (0)

None.

## Warnings (7)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| W1 | CONTRADICTION | Frontmatter (`goldfish_audit`), §8 (`goldfish_audit`) | Frontmatter records `goldfish_audit: specs/deploy-hardening-and-bot-concurrency.audit.1.md` while §8 still states `goldfish_audit: pending`. |
| W2 | CONTRADICTION | AC-1, AC-2, §3 | AC-1 hardcodes `-d contea` in `docker-compose.prod.yml` while AC-2 parameterizes `-d "${ODOO_DB:-contea}"` in `deploy.yml`, so any non-default `ODOO_DB` upgrades a database other than the one Odoo serves. |
| W3 | HIDDEN_ASSUMPTION | AC-2, §3 (`deploy.yml`) | AC-2 executes `run --rm odoo ... -u l10n_ve_compliance_manager` before `up -d --build` without specifying whether the live `odoo` container is stopped or whether the existing image already satisfies newly pulled image-level dependencies. |
| W4 | HIDDEN_ASSUMPTION | AC-1, T-01 (`docker-compose.prod.yml`) | AC-1 expects `docker compose -f docker-compose.prod.yml config` to validate without errors, assuming referenced variables have defaults even though `docs/context/devops.md` documents `.env.prod` as gitignored outside the repo. |
| W5 | HIDDEN_ASSUMPTION | AC-4, §3 (`_spawn_bot_webhook_thread`) | `_spawn_bot_webhook_thread` starts an unbounded `threading.Thread(daemon=True)` per bot message with no concurrency limit or graceful shutdown semantics, leaving connection-pool exhaustion across the 2 workers and in-flight termination on worker recycling unaddressed. |
| W6 | GAP | §3 (`_dispatch_bot_webhook`) | §3 groups `ctx = dict(self.env.context)` with primitives despite `env.context` potentially holding mutable or non-primitive values, and omits `self.env.su` when reconstructing `api.Environment(cr, uid, ctx)` in `_worker()`. |
| W7 | GAP | §3 (`_process_bot_webhook_sync`) | §3 calls `channel._post_bot_error(...)` on the same cursor after catching any `Exception` without rolling back, so a PostgreSQL error that aborts the transaction will cause `_post_bot_error(...)` to fail instead of posting the error message. |

## Info (5)

| # | Category | Location | Finding |
|---|----------|----------|---------|
| I1 | AMBIGUITY | Frontmatter (`write_scope`, `test_command`), §4 (`T-01`) | `T-01` describes host YAML/Nginx checks only in prose without naming a script or assertion command, while frontmatter leaves `write_scope: []` and `test_command: ""` empty. |
| I2 | AMBIGUITY | AC-3, §3 (`config/nginx/prod.conf`) | §3 requires the three commented Nginx lines to appear "exactamente ... antes de `location /websocket`", a positional and exact-spacing constraint absent from AC-3. |
| I3 | GAP | AC-4, §3 (`_spawn_bot_webhook_thread`, `_process_bot_webhook_sync`) | Exception handling invokes `_logger.exception(...)` without explicitly ruling out logging `body` or secret header values as warned in `docs/context/ai-assistant.md`. |
| I4 | HIDDEN_ASSUMPTION | §1 (`I want`) | §1 references "llamadas HTTP de 60 s", a timeout value not stated in `docs/context/ai-assistant.md`, AC-4, or §3. |
| I5 | CONTRADICTION | §4–§7 (`G7`) | The spec omits §5 and §6 between §4 and §7 while marking `G7` ("Sin secciones añadidas ni reordenadas") as checked. |

## 8. Navigator overrides

None.

## Auditor's note

Every AC maps to at least one test, every test maps to an AC, and the interface contracts cover the declared behavior without smuggling out-of-scope items back in. The 7 warnings center on operational edge cases (`ODOO_DB` mismatch, pre-build `-u` against live container/image, `.env.prod` absence, unbounded daemon threads, `su`/`ctx` capture, and aborted-cursor error posting) and §8 metadata drift.
