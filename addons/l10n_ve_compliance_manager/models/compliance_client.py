from odoo import api, fields, models


class ComplianceClient(models.Model):
    _name = 'l10n.ve.compliance.client'
    _description = 'Compliance Client'

    name = fields.Char(string='Nombre', required=True)
    partner_id = fields.Many2one('res.partner', string='Contacto', required=True)
    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        required=True,
        default=lambda self: self.env.company,
    )
    accountant_id = fields.Many2one('res.users', string='Contador')
    rif = fields.Char(string='RIF')
    rif_last_digit = fields.Integer(string='Último dígito RIF', compute='_compute_rif_last_digit')
    is_spe = fields.Boolean(
        string='Sujeto Pasivo Especial',
        default=False,
        help='Si está activo, los vencimientos SENIAT se calculan con el '
             'calendario oficial según el último dígito del RIF.',
    )
    applicable_type_ids = fields.Many2many(
        'l10n.ve.obligation.type',
        string='Obligaciones Aplicables',
        help='Tipos de obligación que la generación automática crea para este '
             'cliente.',
    )
    activity_type = fields.Selection([
        ('comercio', 'Comercio'),
        ('servicios', 'Servicios'),
        ('industria', 'Industria'),
        ('mixto', 'Mixto'),
    ], string='Tipo de actividad')
    municipality = fields.Char(string='Municipio')
    obligation_ids = fields.One2many('l10n.ve.obligation', 'client_id', string='Obligaciones')
    document_ids = fields.One2many('l10n.ve.document', 'client_id', string='Documentos')
    alert_ids = fields.One2many('l10n.ve.alert', 'client_id', string='Alertas')
    compliance_status = fields.Selection([
        ('al_dia', 'Al día'),
        ('pendiente', 'Pendiente'),
        ('vencido', 'Vencido'),
    ], string='Estado de cumplimiento', compute='_compute_compliance_status')
    compliance_score = fields.Float(string='Puntuación de cumplimiento', compute='_compute_compliance_score')
    document_score = fields.Float(
        string='Puntuación documental',
        compute='_compute_document_score',
        help='% de documentos requeridos con estado válido',
    )
    last_alert_date = fields.Datetime(string='Fecha de última alerta')
    pending_alert_count = fields.Integer(string='Alertas pendientes', compute='_compute_pending_alert_count')
    partner_image_1920 = fields.Binary(
        string='Logo',
        related='partner_id.image_1920',
    )
    cartelera_status_current_ids = fields.One2many(
        'l10n.ve.cartelera.status',
        'client_id',
        compute='_compute_cartelera_status_current',
        search='_search_cartelera_status_current_ids',
        string='Cartelera Mes Actual',
    )
    cartelera_valid_count = fields.Integer(
        string='Documentos al día',
        compute='_compute_cartelera_summary',
    )
    cartelera_total_count = fields.Integer(
        string='Documentos totales',
        compute='_compute_cartelera_summary',
    )
    cartelera_pending_count = fields.Integer(
        string='Documentos pendientes',
        compute='_compute_cartelera_summary',
    )
    cartelera_progress = fields.Float(
        string='Progreso cartelera',
        compute='_compute_cartelera_summary',
    )

    @api.depends('rif')
    def _compute_rif_last_digit(self):
        for client in self:
            digits = [c for c in (client.rif or '') if c.isdigit()]
            client.rif_last_digit = int(digits[-1]) if digits else 0

    @api.depends('obligation_ids.state', 'obligation_ids.due_date')
    def _compute_compliance_status(self):
        today = fields.Date.context_today(self)
        for client in self:
            active = client.obligation_ids.filtered(
                lambda obligation: obligation.state != 'cancelled'
            )
            overdue = active.filtered(
                lambda obligation: obligation.state == 'overdue'
                or (
                    obligation.state == 'pending'
                    and obligation.due_date
                    and obligation.due_date < today
                )
            )
            pending = active.filtered(
                lambda obligation: obligation.state == 'pending'
            )
            if overdue:
                client.compliance_status = 'vencido'
            elif pending:
                client.compliance_status = 'pendiente'
            else:
                client.compliance_status = 'al_dia'

    @api.depends('obligation_ids.state', 'obligation_ids.due_date')
    def _compute_compliance_score(self):
        today = fields.Date.context_today(self)
        for client in self:
            active = client.obligation_ids.filtered(
                lambda obligation: obligation.state != 'cancelled'
            )
            total = len(active)
            if not total:
                client.compliance_score = 100.0
                continue
            subject = active.filtered(
                lambda obligation: obligation.state == 'overdue'
                or (
                    obligation.state == 'pending'
                    and obligation.due_date
                    and obligation.due_date < today
                )
            )
            client.compliance_score = round((total - len(subject)) * 100.0 / total, 2)

    @api.depends('document_ids.state', 'document_ids.document_type_id')
    def _compute_document_score(self):
        required_types = self.env['l10n.ve.document.type'].search([
            ('required_for', '=', 'company'),
        ])
        if not required_types:
            for client in self:
                client.document_score = 100.0
            return
        required_ids = set(required_types.ids)
        total_req = len(required_ids)
        for client in self:
            valid_type_ids = {
                d.document_type_id.id
                for d in client.document_ids
                if d.state == 'valid' and d.document_type_id.id in required_ids
            }
            client.document_score = round(len(valid_type_ids) * 100.0 / total_req, 2)

    @api.depends('alert_ids.state')
    def _compute_pending_alert_count(self):
        for client in self:
            client.pending_alert_count = len(
                client.alert_ids.filtered(
                    lambda alert: alert.state == 'pending'
                )
            )

    def action_open_cartelera_gaps(self):
        """Abrir vista de brechas de cartelera (state='missing') para este cliente."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Brechas Cartelera',
            'res_model': 'l10n.ve.cartelera.status',
            'view_mode': 'list,form',
            'domain': [('client_id', '=', self.id), ('state', '=', 'missing')],
            'context': {'default_client_id': self.id},
        }

    def action_generate_obligations(self):
        """Generar las obligaciones del mes actual y el siguiente (RF-12)."""
        self.ensure_one()
        created = self.env['l10n.ve.obligation']._generate_window_for_client(self)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'message': f'Se generaron {created} obligaciones para {self.name}.',
            },
        }

    @api.depends('cartelera_status_current_ids.state')
    def _compute_cartelera_summary(self):
        """Resume la cartelera del mes actual para la tarjeta kanban."""
        for client in self:
            statuses = client.cartelera_status_current_ids
            total = len(statuses)
            valid = len(statuses.filtered(lambda status: status.state == 'valid'))
            client.cartelera_total_count = total
            client.cartelera_valid_count = valid
            client.cartelera_pending_count = total - valid
            client.cartelera_progress = round(valid * 100.0 / total, 1) if total else 0.0

    def _compute_cartelera_status_current(self):
        """Obtiene los statuses de cartelera del mes actual en un solo batch."""
        today = fields.Date.context_today(self)
        current_year = today.year
        current_month = str(today.month)
        Status = self.env['l10n.ve.cartelera.status']
        all_statuses = Status.search([
            ('client_id', 'in', self.ids),
            ('year', '=', current_year),
            ('month', '=', current_month),
        ]) if self.ids else Status.browse()
        by_client = {}
        for st in all_statuses:
            by_client.setdefault(st.client_id.id, []).append(st.id)
        for client in self:
            client.cartelera_status_current_ids = Status.browse(by_client.get(client.id, []))

    def _search_cartelera_status_current_ids(self, operator, value):
        """Traduce búsquedas sobre el One2many computado del mes actual.

        Soporta el filtro «está / no está seteado» (True/False) y la búsqueda
        por id de status ('=' / 'in'); el resto delega en el motor de dominios.
        """
        today = fields.Date.context_today(self)
        current = self.env['l10n.ve.cartelera.status'].search([
            ('year', '=', today.year),
            ('month', '=', str(today.month)),
        ])
        current_client_ids = current.client_id.ids

        # True: el cliente tiene cartelera del mes; False: no tiene
        if isinstance(value, bool) and operator in ('=', '!='):
            has_status = (value is True) == (operator == '=')
            return [('id', 'in' if has_status else 'not in', current_client_ids)]

        if operator in ('=', 'in'):
            if operator == '=':
                value = [value]
            matched = current.filtered(lambda status: status.id in value)
            return [('id', 'in', matched.client_id.ids)]

        return NotImplemented
