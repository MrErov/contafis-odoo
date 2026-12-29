---
template: spec
version: 0.1.0
phase: 1
consumed_by: [01-sdd-spec-writer, 02-egm-goldfish-audit, 03-tdd-cycle, 05-drift-control]
estimated_tokens_to_fill: 2000-4000
max_lines: 120
us_id: ola-5-deploy-and-bot-async
spec_version: 0.1.0
created_by: 01-sdd-spec-writer
created_at: 2026-12-28
status: approved
goldfish_audit: specs/deploy-hardening-and-bot-concurrency.audit.2.md
drift_report: pending
write_scope: []
test_command: ""
---

# Spec — Ola 5: Hardening de CD/CI y Concurrencia del Bot Discuss (#10, #11)

## 1. [M] User Story
**As a** operador y administrador de ContaFis en producción,
**I want** que los pushes/PRs a `main` disparen CI y E2E, que `deploy.yml` ejecute `-u l10n_ve_compliance_manager` antes de levantar contenedores sin re-instalar `-i base`, que la plantilla TLS `:443` de Nginx incluya el bloqueo de `/web/database/` lista para certbot, y que las llamadas HTTP de 60 s del Bot Discuss se desacoplen del worker web vía `cr.postcommit` + hilo daemon,
**So that** producción aplique migraciones/reglas de seguridad de forma determinista y no se congelen los 2 workers HTTP ante consultas concurrentes al asistente IA.

**Bounded context:** `devops` (`docs/context/devops.md`), `ai-assistant` (`docs/context/ai-assistant.md`).

**Out of scope:**
- Retiro del servicio `chromadb` en `docker-compose.prod.yml` (Ola 8).
- Poda de `l10n.ve.chat.history`, `_get_conversation_history`, `api_token` o parches WebSocket JS (Ola 6).
- Activar TLS en runtime sin certificado certbot, o agregar nuevos servicios externos (Celery/Redis/queue_job), modelos, campos o vistas XML.

## 2. [M] Acceptance Criteria
- **AC-1** Given `docker-compose.prod.yml`, When se inspecciona `services.odoo.command`, Then no contiene los argumentos `-i` ni `base`, conservando `odoo`, `--config=/etc/odoo/odoo.conf`, `--proxy-mode`, `--workers=2`, `-d`, `contea`, y `docker compose -f docker-compose.prod.yml config` valida sin errores.
- **AC-2** Given `.github/workflows/deploy.yml` (que corre bajo `set -euo pipefail` con `./addons` montado como volumen bind en `docker-compose.prod.yml`), When se inspecciona el paso remoto `Pull and deploy`, Then ejecuta `sudo docker compose -f /opt/contafis/docker-compose.prod.yml run --rm odoo odoo --config=/etc/odoo/odoo.conf -d "${ODOO_DB:-contea}" -u l10n_ve_compliance_manager --stop-after-init --workers=0` **antes** de `sudo docker compose -f /opt/contafis/docker-compose.prod.yml up -d --build` (abortando el deploy si `-u` falla).
- **AC-3** Given `.github/workflows/ci.yml`, `.github/workflows/e2e.yml` y `config/nginx/prod.conf`, Then ambos workflows incluyen `main` junto a `19.0` (`branches: [19.0, main]`) en `on.push` y `on.pull_request`, y el bloque comentado `server { listen 443 ssl; ... }` de `config/nginx/prod.conf` incluye las 3 líneas comentadas `#     location ~ ^/web/database/ {`, `#         return 404;`, `#     }` equivalentes al bloque `:80`.
- **AC-4** Given `discuss.channel.message_post()` interceptando un mensaje de usuario hacia el bot ContaFis, When corre en modo test (`self.env.registry.in_test_mode()` es `True`), Then delega en `_dispatch_bot_webhook(user.id, self.env.company.id, body)` que ejecuta `_process_bot_webhook_sync(user.id, self.env.company.id, body)` de forma síncrona (preservando respuesta/errores de `_call_webhook`/`_post_bot_response`/`_post_bot_error`); When corre fuera de modo test (`in_test_mode()` es `False`), Then `message_post()` registra un callback en `self.env.cr.postcommit.add(...)` sin capturar `self` y sin invocar `requests.post()`, y al ejecutarse el callback lanza un `threading.Thread(daemon=True)` vía `@staticmethod _spawn_bot_webhook_thread(...)` que abre un cursor nuevo (`Registry(db_name).cursor()`), ejecuta `_process_bot_webhook_sync(...)`, hace `cr.commit()` y loggea cualquier excepción en `_logger.exception(...)` sin propagarla.

## 3. [M] Interface Contracts
- **N/A HTTP — contrato de infraestructura (YAML/Nginx) y método ORM interno** en `addons/l10n_ve_compliance_manager/models/discuss_channel.py`.
- `docker-compose.prod.yml`: `services.odoo.command` = `["odoo", "--config=/etc/odoo/odoo.conf", "--proxy-mode", "--workers=2", "-d", "contea"]`.
- `.github/workflows/deploy.yml`: tras `git pull --ff-only origin main` en `/opt/contafis` y antes de `up -d --build` (bajo `set -euo pipefail`; `run --rm odoo` arranca `depends_on: db` con healthcheck y monta `./addons:/mnt/extra-addons:ro`), ejecuta `sudo docker compose -f /opt/contafis/docker-compose.prod.yml run --rm odoo odoo --config=/etc/odoo/odoo.conf -d "${ODOO_DB:-contea}" -u l10n_ve_compliance_manager --stop-after-init --workers=0`.
- `.github/workflows/ci.yml` y `.github/workflows/e2e.yml`: `on.push.branches: [19.0, main]` y `on.pull_request.branches: [19.0, main]`.
- `config/nginx/prod.conf`: dentro del bloque comentado `listen 443 ssl;` y antes de `location /websocket`, declara exactamente las 3 líneas comentadas `#     location ~ ^/web/database/ {`, `#         return 404;`, `#     }`.
- `DiscussChannel.message_post(**kwargs)`: tras `super().message_post(**kwargs)` y resolver `user`, reemplaza la llamada directa `try: self._call_webhook(...)` por `self._dispatch_bot_webhook(user.id, self.env.company.id, body)` y retorna `message`.
- `DiscussChannel._dispatch_bot_webhook(self, user_id: int, company_id: int, body: str) -> None`: `self.ensure_one()`; si `self.env.registry.in_test_mode()` llama `self._process_bot_webhook_sync(user_id, company_id, body)`; si no, captura primitivos `db_name = self.env.cr.dbname`, `channel_id = self.id`, `uid = self.env.uid`, `ctx = dict(self.env.context)` y registra `self.env.cr.postcommit.add(lambda: DiscussChannel._spawn_bot_webhook_thread(db_name, uid, ctx, channel_id, user_id, company_id, body))` sin capturar `self`.
- `DiscussChannel._spawn_bot_webhook_thread(db_name, uid, ctx, channel_id, user_id, company_id, body) -> threading.Thread` (`@staticmethod`): inicia `threading.Thread(target=_worker, name=f"contafis-bot-{channel_id}", daemon=True)` y lo retorna; `_worker()` abre `with Registry(db_name).cursor() as cr:`, construye `env = api.Environment(cr, uid, ctx)`, invoca `env['discuss.channel'].browse(channel_id)._process_bot_webhook_sync(user_id, company_id, body)` y `cr.commit()`, envolviendo en `try/except Exception: _logger.exception(...)`.
- `DiscussChannel._process_bot_webhook_sync(self, user_id: int, company_id: int, body: str) -> None`: `self.ensure_one()`; `channel = self.with_company(company_id)`; `user = channel.env['res.users'].browse(user_id)`; ejecuta `response_data = channel._call_webhook(user, body, channel.id)`; si `response_data`, llama `channel._post_bot_response(response_data)`; ante `Exception`, loggea error y llama `channel._post_bot_error(_("Error al comunicarse con el agente externo. Verifique la configuración."))`.

## 4. [M] Test Plan (TDD seed)
Tests de configuración se validan en el host (checkout raíz); tests ORM viven en `addons/l10n_ve_compliance_manager/tests/test_discuss_bot.py` (con `Registry` mockeado en `T-04` para no escapar del rollback de `TransactionCase`).

| ID | AC | Tipo | Test |
|----|----|------|------|
| T-01 | AC-1, AC-2, AC-3 | static-host | Validación host (`docker compose -f docker-compose.prod.yml config` + verificación YAML/Nginx de `docker-compose.prod.yml`, `.github/workflows/{deploy,ci,e2e}.yml`, `config/nginx/prod.conf`) |
| T-02 | AC-4 | integration | `test_discuss_bot.py::test_message_post_dispatches_sync_in_test_mode` |
| T-03 | AC-4 | integration | `test_discuss_bot.py::test_message_post_registers_postcommit_async_outside_test_mode` |
| T-04 | AC-4 | unit | `test_discuss_bot.py::test_spawn_bot_webhook_thread_runs_with_mocked_cursor_and_logs_errors` |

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
- `us_id`: ola-5-deploy-and-bot-async
- `spec_version`: 0.1.0
- `created_by`: 01-sdd-spec-writer
- `created_at`: 2026-12-28
- `status`: draft
- `goldfish_audit`: pending
- `drift_report`: pending
- `source_story`: N/A (direct spec authorized by Navigator)
- `contexts`: devops, ai-assistant
- `verification_gates`: pre-commit, Odoo test suite `0 failed, 0 error(s)`
