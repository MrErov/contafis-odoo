# CONTEXT: ai-assistant

## Purpose
Integra el Asistente Fiscal (bot IA en Discuss) y la digitalización de facturas mediante la API HTTP del servicio externo `contafis-assistant`, con autenticación por token HMAC efímero.

## Responsibilities
- Interceptar mensajes 1-a-1 con el usuario bot en Discuss y llamar al webhook del asistente.
- Firmar/verificar tokens efímeros (`X-ContaFis-Token`) con secreto compartido.
- Proveer wizard de digitalización de imagen única y lote de hasta 20 recibos con widget OWL.
- Exponer puerto websocket (`contafis_bus_port`) en `session_info`.
- Guardar historial de chat y configuración en Ajustes.

## Public interface
- `discuss.channel` (override `message_post`) — ruteo al bot y formato de respuestas/warnings
- `l10n.ve.assistant.token` helpers (`generate_assistant_token`, verificación HMAC-SHA256)
- `l10n.ve.digitize.wizard`, `l10n.ve.digitize.batch.line`, `l10n.ve.digitize.line`, `digitize_client.post_digitize`
- `l10n.ve.chat.history`, `res.config.settings`, `res.users.api_token`, `ir.http.session_info` (override)
- Assets: `static/src/discuss/*`, `static/src/digitize/batch_runner.{js,xml}`

## Dependencies
- Internal: `compliance-clients`, `vat-book`, `shared-kernel`; pump hacia `l10n.ve.physical.invoice.wizard` y retenciones
- External: `contafis-assistant` (HTTP `requests`), `mail`/`discuss`, `base` bus/websocket

## Persistence / State
- Tablas `l10n_ve_chat_history`, `l10n_ve_digitize_*` (transient); parámetros `ir.config_parameter` `l10n_ve_chat.webhook_url` / `l10n_ve_chat.auth_token`; usuario bot `user_contafis_bot` en `data/res_users_data.xml`.

## Commands
- Build: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0`
- Test: `docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --test-enable --stop-after-init --workers 0 --test-tags /l10n_ve_compliance_manager`
- Run: `docker compose up -d` (requiere `--workers=2` para websocket)

## Gotchas / Observed tech debt
- No loguear tokens ni imágenes; headers con secreto y token firmado.
- El servicio externo puede responder 503 si el corpus no está ingerido (limitación de deployment).
- `digitize_wizard.py` (1054 líneas) es el archivo más grande de este contexto.

## Last updated
2026-12-28 (skill 0.1.0)
