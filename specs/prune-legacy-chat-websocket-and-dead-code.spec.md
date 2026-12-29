---
template: spec
version: 0.1.0
phase: 1
consumed_by: [01-sdd-spec-writer, 02-egm-goldfish-audit, 03-tdd-cycle, 05-drift-control]
estimated_tokens_to_fill: 2000-4000
max_lines: 120
us_id: ola-6-prune-legacy
spec_version: 0.1.0
created_by: 01-sdd-spec-writer
created_at: 2026-12-28
status: approved
goldfish_audit: specs/prune-legacy-chat-websocket-and-dead-code.audit.2.md
drift_report: pending
write_scope: ["addons/l10n_ve_compliance_manager/**", "scripts/test_digitize_real.py"]
test_command: "docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager"
---

# Spec — Ola 6: Poda de Flujos Legacy (Chat, WebSocket y Código Muerto)

## 1. [M] User Story
**As a** mantenedor de ContaFis sobre Odoo 19,
**I want** eliminar definitivamente la pila legacy de chat (`l10n.ve.chat.history`, `res.users.api_token`, `_get_conversation_history`, `partner_contafis_bot`, `scripts/test_digitize_real.py`), los parches WebSocket obsoletos (`bus_port.js`, `bus_websocket_port.js`, `ir_http.py`) y restos muertos (`post_init_hook`, `controllers/`, `sequence_l10n_ve_obligation`, `cartelera_html`, `SENIAT_2026_CALENDAR` en producción),
**So that** el módulo quede limpio, sin menús rotos, sin errores JS latentes y sin ~950 líneas de deuda muerta al actualizar sobre bases de datos existentes (`contea`).

**Bounded context:** `ai-assistant` (`docs/context/ai-assistant.md`), `compliance-clients` (`docs/context/compliance-clients.md`), `fiscal-calendar` (`docs/context/fiscal-calendar.md`).

**Out of scope:**
- Conservar `static/src/discuss/unread_banner_guard.js`, `data/res_users_data.xml::user_contafis_bot` y las claves `ir.config_parameter` (`l10n_ve_chat.webhook_url`, `l10n_ve_chat.auth_token`) + `res.config.settings` del bot Discuss activo.
- Hallazgos de Olas 7–8 (ISLR `create`/`unlink`, Digitize, N+1, vistas/menús, `context_today`, `chromadb`, Ruff).
- Nuevos modelos, campos o funcionalidades.

## 2. [M] Acceptance Criteria
- **AC-1** Given la pila legacy de chat y tokens (`data/res_users_data.xml` usa `<data noupdate="1">` y `user_contafis_bot` no referencia a `partner_contafis_bot`), When se eliminan los archivos y referencias listados en §3 (incluido `'api_token': False` en `test_discuss_bot.py`), Then `'l10n.ve.chat.history' not in env`, `'api_token' not in env['res.users']._fields`, `not hasattr(env['discuss.channel'], '_get_conversation_history')`, `user_contafis_bot` permanece operativo, y el upgrade `-u l10n_ve_compliance_manager` sobre `contea` completa sin errores de FK ni de `ir.model.data`.
- **AC-2** Given que Nginx ya enruta `/websocket` hacia `odoo:8072`, When se eliminan `static/src/discuss/bus_port.js`, `static/src/discuss/bus_websocket_port.js`, `models/ir_http.py` y sus referencias en `__manifest__.py` y `models/__init__.py`, Then `static/src/discuss/unread_banner_guard.js` permanece en `web.assets_backend` (sin `bus_port.js` ni `bus_websocket_port.js`), `models/ir_http.py` no existe (no inyecta `contafis_bus_port`), y tras `-u` + `docker compose restart web` los 9 tests E2E Playwright pasan sin errores JS en consola.
- **AC-3** Given que `SENIAT_2026_CALENDAR` es un atributo de clase en `VeObligation` (`models/obligation.py`) y ni `cartelera_html` ni `sequence_l10n_ve_obligation` tienen llamadores en vistas/reportes, When se eliminan `hooks/`, `controllers/`, `'post_init_hook'`, `sequence_l10n_ve_obligation`, `cartelera_html` + `_compute_cartelera_html` (y `test_cartelera_html_render`), y se mueve `SENIAT_2026_CALENDAR` a `tests/test_seniat_calendar.py`, Then `'cartelera_html' not in env['l10n.ve.compliance.client']._fields`, `not hasattr(env['l10n.ve.obligation'], 'SENIAT_2026_CALENDAR')`, `test_calendar_2026_a1_matches_legacy_dict` pasa contra la constante movida, y la suite completa de Odoo pasa con `0 failed, 0 error(s)`.

## 3. [M] Interface Contracts
- **N/A HTTP — contrato de eliminación de símbolos ORM/XML/JS/archivos** dentro de `addons/l10n_ve_compliance_manager/` y `scripts/test_digitize_real.py`.
- Archivos eliminados (12 archivos): `addons/l10n_ve_compliance_manager/models/chat_history.py`, `views/chat_history_views.xml`, `tests/test_chat_history.py`, `models/res_users.py`, `views/res_users_views.xml`, `models/ir_http.py`, `static/src/discuss/bus_port.js`, `static/src/discuss/bus_websocket_port.js`, `hooks/__init__.py`, `hooks/post_init_hook.py`, `controllers/__init__.py`, `scripts/test_digitize_real.py`.
- `addons/l10n_ve_compliance_manager/__init__.py`: importa únicamente `from . import models, wizards`.
- `addons/l10n_ve_compliance_manager/__manifest__.py`: elimina `'post_init_hook'`, `'views/res_users_views.xml'`, `'views/chat_history_views.xml'`, `'l10n_ve_compliance_manager/static/src/discuss/bus_port.js'` y `'l10n_ve_compliance_manager/static/src/discuss/bus_websocket_port.js'`; conserva `'l10n_ve_compliance_manager/static/src/discuss/unread_banner_guard.js'`.
- `models/__init__.py` y `tests/__init__.py`: eliminan `chat_history`, `ir_http`, `res_users` y `test_chat_history`.
- `views/menu.xml`, `security/ir.model.access.csv`, `security/ir_rule.xml`, `data/res_users_data.xml`, `data/ir_sequence.xml`: eliminan `action_l10n_ve_chat_history`, `menu_l10n_ve_chat_history`, las 3 filas ACL de `l10n.ve.chat.history`, las 3 `ir.rule` de `l10n.ve.chat.history`, `partner_contafis_bot` y `sequence_l10n_ve_obligation`.
- `models/discuss_channel.py`: elimina el método `_get_conversation_history`; conserva el resto intacto.
- `models/compliance_client.py`: elimina `cartelera_html` y `_compute_cartelera_html` (conserva `cartelera_valid_count`/`total_count`/`pending_count`/`progress`); `tests/test_compliance_client.py` elimina `test_cartelera_html_render`.
- `models/obligation.py` y `tests/test_seniat_calendar.py`: mueve el atributo de clase `VeObligation.SENIAT_2026_CALENDAR` de `models/obligation.py` a constante de módulo en `tests/test_seniat_calendar.py` (donde `test_calendar_2026_a1_matches_legacy_dict` lo consulta directamente).
- `tests/test_discuss_bot.py`: en `test_bot_works_without_api_token`, elimina la clave `'api_token': False` del dict `create()` sobre `res.users` (el campo ya no existe).

## 4. [M] Test Plan (TDD seed)
Todos los tests de regresión viven en `addons/l10n_ve_compliance_manager/tests/` y la verificación E2E corre con Playwright (`npm run test:e2e`). Nota de baseline: al retirar `test_chat_history.py` y `test_cartelera_html_render` el conteo total de tests bajará en la cantidad exacta de esos tests legacy retirados (más los tests de guardia nuevos).

| ID | AC | Tipo | Test |
|----|----|------|------|
| T-01 | AC-1 | integration | `test_discuss_bot.py::test_legacy_chat_history_and_api_token_removed` |
| T-02 | AC-2 | integration | `test_discuss_bot.py::test_legacy_bus_port_removed_and_unread_guard_kept` |
| T-03 | AC-3 | integration | `test_compliance_client.py::test_legacy_cartelera_html_and_calendar_dict_removed` |
| T-04 | AC-2 | e2e | `npm run test:e2e` (9/9 pasando, consola libre de errores JS tras `docker compose restart web`) |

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
- `us_id`: ola-6-prune-legacy
- `spec_version`: 0.1.0
- `created_by`: 01-sdd-spec-writer
- `created_at`: 2026-12-28
- `status`: draft
- `goldfish_audit`: pending
- `drift_report`: pending
- `source_story`: N/A (direct spec authorized by Navigator)
- `contexts`: ai-assistant, compliance-clients, fiscal-calendar
- `verification_gates`: pre-commit, Odoo test suite `0 failed, 0 error(s)`, Playwright E2E
