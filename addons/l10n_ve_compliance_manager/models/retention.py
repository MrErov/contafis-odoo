from odoo import api, fields, models


class VeRetention(models.Model):
    _name = 'l10n.retention'
    _description = 'Retención'

    company_id = fields.Many2one(
        'res.company', string='Compañía',
        default=lambda self: self.env.company,
        required=True,
    )
    name = fields.Char(
        string='Nombre',
        required=True,
        copy=False,
        default='Nuevo',
    )
    partner_id = fields.Many2one('res.partner', string='Contacto')
    amount = fields.Monetary(string='Monto')
    currency_id = fields.Many2one(
        'res.currency', string='Moneda',
        default=lambda self: self.env.company.currency_id.id,
    )
    date = fields.Date(string='Fecha')
    invoice_id = fields.Many2one('account.move', string='Factura', ondelete='cascade')
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('posted', 'Publicada'),
        ('cancel', 'Cancelada'),
    ], string='Estado', default='draft')

    @api.model_create_multi
    def create(self, vals_list):
        Sequence = self.env['ir.sequence'].sudo()
        for vals in vals_list:
            name = vals.get('name')
            if not (name or '').strip() or name == 'Nuevo':
                company_id = vals.get('company_id') or self.env.company.id
                seq = Sequence.search([
                    ('code', '=', 'l10n.retention'),
                    ('company_id', '=', company_id),
                ], limit=1)
                if not seq:
                    seq = Sequence.create({
                        'name': f'Retención ({company_id})',
                        'code': 'l10n.retention',
                        'prefix': 'RET-%(year)s-',
                        'padding': 4,
                        'number_increment': 1,
                        'number_next': 1,
                        'company_id': company_id,
                    })
                vals['name'] = seq.next_by_id()
        return super().create(vals_list)

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_post(self):
        self.write({'state': 'posted'})

    def action_cancel(self):
        self.write({'state': 'cancel'})
