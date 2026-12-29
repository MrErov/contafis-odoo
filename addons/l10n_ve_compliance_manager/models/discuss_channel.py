import logging
import threading
import time

import requests
from odoo import api, models
from odoo.modules.registry import Registry
from odoo.tools import config
from odoo.tools.translate import _

from .assistant_token import generate_assistant_token

_logger = logging.getLogger(__name__)

# Disclaimer legal para respuestas del asistente
LEGAL_DISCLAIMER = _(
    "\n\n⚠️ Esta respuesta es generada por un asistente de IA y tiene carácter meramente informativo. "
    "No constituye asesoría legal, fiscal ni profesional. Para decisiones importantes, "
    "consulte a un profesional calificado."
)


class DiscussChannel(models.Model):
    _inherit = 'discuss.channel'

    def _is_contafis_bot_channel(self, author_id):
        """Check if the message is from a user to the ContaFis bot."""
        bot_user = self.env.ref('l10n_ve_compliance_manager.user_contafis_bot', raise_if_not_found=False)
        if not bot_user:
            return False
        bot_partner_id = bot_user.partner_id.id
        # Check if this is a 1-on-1 channel with the bot
        if self.channel_type == 'chat':
            partners = self.channel_member_ids.mapped('partner_id')
            return bot_partner_id in partners.ids and len(partners) == 2
        return False

    def message_post(self, **kwargs):
        """Override message_post to intercept messages to the bot."""
        # Get the message body and author
        body = kwargs.get('body', '')
        author_id = kwargs.get('author_id') or self.env.user.partner_id.id

        # Call parent to post the message first
        message = super().message_post(**kwargs)

        bot_user = self.env.ref('l10n_ve_compliance_manager.user_contafis_bot', raise_if_not_found=False)
        if not bot_user:
            return message

        bot_partner_id = bot_user.partner_id.id

        # Skip messages sent by the bot itself (prevent infinite loop)
        if author_id == bot_partner_id:
            return message

        # Only intercept in 1-on-1 channels with the bot
        if not self._is_contafis_bot_channel(author_id):
            return message

        # Resolve the sender: prefer env.user, fallback to partner lookup
        if self.env.user and self.env.user.partner_id.id == author_id:
            user = self.env.user
        else:
            user = self.env['res.users'].search([
                ('partner_id', '=', author_id)
            ], limit=1)

        _logger.info("BOT DEBUG - Resolved user: %s (ID: %s), Author ID: %s, Env User: %s",
                     user.name if user else 'None', user.id if user else 'None', author_id, self.env.user.id)

        if not user:
            _logger.warning("Message from partner without user: %s", author_id)
            self._post_bot_error(_("⚠️ No se puede identificar tu usuario para procesar la consulta."))
            return message

        # Desacoplar la llamada HTTP del worker web en producción (síncrono en modo test)
        self._dispatch_bot_webhook(user.id, self.env.company.id, body)

        return message

    def _is_test_mode(self):
        """True cuando Odoo ejecuta pruebas automatizadas (despacho síncrono determinista)."""
        return bool(
            getattr(threading.current_thread(), 'testing', False)
            or config['test_enable']
        )

    def _dispatch_bot_webhook(self, user_id, company_id, body):
        """Ejecuta el webhook síncronamente en modo test o vía postcommit + hilo daemon."""
        self.ensure_one()
        if self._is_test_mode():
            self._process_bot_webhook_sync(user_id, company_id, body)
            return

        db_name = self.env.cr.dbname
        channel_id = self.id
        uid = self.env.uid
        ctx = dict(self.env.context)
        self.env.cr.postcommit.add(
            lambda: DiscussChannel._spawn_bot_webhook_thread(
                db_name, uid, ctx, channel_id, user_id, company_id, body,
            )
        )

    @staticmethod
    def _spawn_bot_webhook_thread(db_name, uid, ctx, channel_id, user_id, company_id, body):
        """Lanza un hilo daemon con cursor propio para no bloquear workers HTTP."""
        def _worker():
            try:
                with Registry(db_name).cursor() as cr:
                    env = api.Environment(cr, uid, ctx)
                    env['discuss.channel'].browse(channel_id)._process_bot_webhook_sync(
                        user_id, company_id, body,
                    )
                    cr.commit()
            except Exception:
                _logger.exception(
                    "Error en hilo async del bot ContaFis (channel_id=%s)", channel_id,
                )

        thread = threading.Thread(
            target=_worker,
            name=f"contafis-bot-{channel_id}",
            daemon=True,
        )
        thread.start()
        return thread

    def _process_bot_webhook_sync(self, user_id, company_id, body):
        """Invoca el webhook del asistente y publica respuesta o error en el canal."""
        self.ensure_one()
        channel = self.with_company(company_id)
        user = channel.env['res.users'].browse(user_id)
        try:
            response_data = channel._call_webhook(user, body, channel.id)
            if response_data:
                channel._post_bot_response(response_data)
        except Exception as e:
            _logger.error("Error calling webhook: %s", e)
            channel._post_bot_error(
                _("Error al comunicarse con el agente externo. Verifique la configuración.")
            )

    def _is_configured(self):
        """Check if the webhook is configured."""
        webhook_url = self.env['ir.config_parameter'].sudo().get_param('l10n_ve_chat.webhook_url', '')
        return bool(webhook_url)

    def _post_bot_error(self, msg):
        """Post an error/warning message as the bot."""
        bot_user = self.env.ref('l10n_ve_compliance_manager.user_contafis_bot', raise_if_not_found=False)
        if bot_user:
            self.sudo().message_post(
                body=msg,
                author_id=bot_user.partner_id.id,
                message_type='comment',
                subtype_xmlid='mail.mt_comment',
            )

    def _call_webhook(self, user, question, channel_id):
        """Call the configured webhook with the user's question."""
        if not self._is_configured():
            # Post a configuration warning as the bot
            bot_user = self.env.ref('l10n_ve_compliance_manager.user_contafis_bot', raise_if_not_found=False)
            if bot_user:
                self.sudo().message_post(
                    body=_("⚠️ El Asistente de IA no está configurado. Ve a Ajustes > General > Asistente de IA y pega la URL de tu agente (n8n, LangChain, OpenAI, etc.)."),
                    author_id=bot_user.partner_id.id,
                    message_type='comment',
                    subtype_xmlid='mail.mt_comment',
                )
            return None

        webhook_url = self.env['ir.config_parameter'].sudo().get_param('l10n_ve_chat.webhook_url', '')

        secret = (
            self.env['ir.config_parameter']
            .sudo()
            .get_param('l10n_ve_chat.auth_token', '')
            or ''
        ).strip()
        if not secret:
            # Fail closed: without the shared secret the assistant cannot
            # verify the signed token, so there is nothing to authenticate.
            _logger.warning(
                "No hay secreto compartido configurado: se cancela la llamada al agente."
            )
            self._post_bot_error(
                _("🔐 Falta configurar el secreto compartido del Asistente de IA. "
                  "Ve a Ajustes → General → Asistente de IA.")
            )
            return None

        try:
            token = generate_assistant_token(
                secret,
                uid=user.id,
                company_id=self.env.company.id,
            )
        except ValueError:
            _logger.exception("No se pudo firmar el token efímero del asistente.")
            self._post_bot_error(
                _("🔐 No se pudo firmar la solicitud al Asistente de IA. "
                  "Verificá el secreto compartido en Ajustes.")
            )
            return None

        # FastAPI expects: {"message": "text"} with X-ContaFis-Token: <token>
        payload = {'message': question}
        headers = {
            'Content-Type': 'application/json',
            'X-ContaFis-Token': token,
            'X-API-Key': secret,
        }

        # Never log header values: they carry the signed token and the shared
        # secret of the assistant.
        _logger.info(
            "BOT WEBHOOK - URL: %s, Payload keys: %s, Header names: %s",
            webhook_url,
            sorted(payload),
            sorted(headers),
        )

        start_time = time.time()
        try:
            response = requests.post(
                webhook_url,
                json=payload,
                headers=headers,
                timeout=60,
                allow_redirects=False,
            )
        except requests.Timeout:
            elapsed = time.time() - start_time
            _logger.error("Timeout calling webhook after %.2fs: %s", elapsed, webhook_url)
            self._post_bot_error(_("⏱️ Timeout al comunicarse con el agente. Reintente en unos minutos."))
            return None
        except requests.RequestException as e:
            elapsed = time.time() - start_time
            _logger.error("Request error after %.2fs: %s", elapsed, e)
            self._post_bot_error(_("❌ Error de comunicación con el agente. Verifique la URL del webhook."))
            return None

        elapsed = time.time() - start_time
        _logger.info("BOT WEBHOOK - Response received in %.2fs, status: %s", elapsed, response.status_code)

        if 300 <= response.status_code < 400:
            # The token must never follow a redirect to another origin.
            self._post_bot_error(
                _("❌ La URL del agente redirige a otro destino. "
                  "Configurá la URL final del webhook en Ajustes.")
            )
            return None
        if response.status_code in (401, 403):
            # The assistant rejected the signed token (wrong/absent shared
            # secret or a clock outside the allowed skew).
            self._post_bot_error(
                _("🔐 El asistente rechazó la autenticación. "
                  "Verificá el secreto compartido en Ajustes → ContaFis AI.")
            )
            return None
        if response.status_code == 503:
            # The agent could not validate the signed token right now.
            self._post_bot_error(
                _("🔄 No se pudo validar tu identidad en este momento. Reintentá en unos minutos.")
            )
            return None
        if response.status_code >= 500:
            self._post_bot_error(_("🔧 Error del servidor del agente. Reintente en unos minutos."))
            return None
        if response.status_code >= 400:
            self._post_bot_error(_("❌ Error en la petición al agente. Verifique el formato del payload."))
            return None

        try:
            return response.json()
        except ValueError:
            self._post_bot_error(_("⚠️ Respuesta inválida del agente. Se esperaba JSON."))
            return None

    def _get_conversation_history(self, channel_id):
        """Get recent messages from the channel for context."""
        messages = self.env['mail.message'].search([
            ('model', '=', 'discuss.channel'),
            ('res_id', '=', channel_id),
            ('message_type', '=', 'comment'),
        ], order='create_date desc', limit=20)

        history = []
        bot_user = self.env.ref('l10n_ve_compliance_manager.user_contafis_bot', raise_if_not_found=False)
        bot_partner_id = bot_user.partner_id.id if bot_user else None

        for msg in reversed(messages):
            if msg.author_id.id == bot_partner_id:
                role = 'assistant'
            else:
                role = 'user'
            history.append({
                'role': role,
                'content': msg.body,
            })
        return history

    def _post_bot_response(self, response_data):
        """Post the bot's response to the channel."""
        bot_user = self.env.ref('l10n_ve_compliance_manager.user_contafis_bot', raise_if_not_found=False)
        if not bot_user:
            return

        # Handle both 'response' (legacy) and 'answer' (FastAPI) fields
        response = response_data.get('response') or response_data.get('answer', '')
        warnings = response_data.get('warnings', [])

        body = response
        if warnings:
            # Format warnings: extract 'message' from dict, fallback to str
            # Use plain text with Unicode bullets to avoid OWL rendering issues
            formatted_warnings = []
            for w in warnings:
                if isinstance(w, dict):
                    msg = w.get('message', str(w))
                else:
                    msg = str(w)
                formatted_warnings.append(f'\n  • {msg}')
            warning_text = ''.join(formatted_warnings)
            body += f'\n\n⚠️ Advertencias:{warning_text}'

        # Add legal disclaimer
        body += LEGAL_DISCLAIMER

        self.sudo().message_post(
            body=body,
            author_id=bot_user.partner_id.id,
            message_type='comment',
            subtype_xmlid='mail.mt_comment',
        )
