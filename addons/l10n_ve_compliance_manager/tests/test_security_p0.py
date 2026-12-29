"""Regresiones de los hallazgos P0 de la auditoría (2026-11-16).

Cubre:
- P0-03: el bot de ContaFis no debe tener una contraseña utilizable.
- P0-01/P0-02: aislamiento por compañía de cartelera, retenciones,
  planilla IVA y generador de libro.
- P0-01 (residual): aislamiento por cartera de cartelera y acceso del
  contador de cumplimiento al generador de libro.
- P0-02: el generador de libro deja de estar expuesto a ``base.group_user``.
"""

import os

from odoo.exceptions import AccessDenied, AccessError
from odoo.modules.module import get_module_path
from odoo.tests import TransactionCase, tagged

BOT_XMLID = 'l10n_ve_compliance_manager.user_contafis_bot'
LEGACY_BOT_PASSWORD = 'bot_unusable_password_123'


@tagged('post_install', '-at_install')
class TestSecurityP0BotCredentials(TransactionCase):
    """P0-03: el bot no puede autenticarse con la credencial filtrada."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.bot = cls.env.ref(BOT_XMLID, raise_if_not_found=False)

    def test_bot_exists(self):
        self.assertTrue(self.bot, 'El usuario bot del módulo debe existir.')

    def test_bot_has_no_password(self):
        self.assertTrue(self.bot)
        # ``password`` is a computed field, so it always reads as empty.
        # Check the stored hash directly.
        self.env.cr.execute(
            'SELECT password FROM res_users WHERE id = %s', (self.bot.id,),
        )
        self.assertIsNone(
            self.env.cr.fetchone()[0],
            'El bot no debe tener contraseña almacenada.',
        )

    def test_legacy_bot_password_cannot_authenticate(self):
        self.assertTrue(self.bot)
        with self.assertRaises(AccessDenied):
            self.env['res.users'].authenticate(
                {
                    'type': 'password',
                    'login': self.bot.login,
                    'password': LEGACY_BOT_PASSWORD,
                },
                {},
            )

    def test_bot_data_file_has_no_password_field(self):
        module_path = get_module_path('l10n_ve_compliance_manager')
        self.assertTrue(module_path)
        path = os.path.join(module_path, 'data', 'res_users_data.xml')
        with open(path, encoding='utf-8') as handle:
            content = handle.read()
        self.assertNotIn(LEGACY_BOT_PASSWORD, content)
        self.assertNotIn('<field name="password">', content)


@tagged('post_install', '-at_install')
class TestSecurityP0CompanyIsolation(TransactionCase):
    """P0-01/P0-02: ningún modelo filtra registros de otra compañía."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env['res.company'].create({'name': 'P0 Isolation B'})
        cls.admin = cls.env.ref('base.user_admin')
        cls.admin.write({'company_ids': [(4, cls.company_b.id)]})

        cls.partner_a = cls.env['res.partner'].create({'name': 'P0 Partner A'})
        cls.partner_b = cls.env['res.partner'].create({'name': 'P0 Partner B'})
        Client = cls.env['l10n.ve.compliance.client']
        cls.client_a = Client.create({
            'name': 'P0 Client A',
            'partner_id': cls.partner_a.id,
            'company_id': cls.company_a.id,
        })
        cls.client_b = Client.create({
            'name': 'P0 Client B',
            'partner_id': cls.partner_b.id,
            'company_id': cls.company_b.id,
        })

        cls.document_type = cls.env['l10n.ve.document.type'].create({
            'name': 'P0 Document Type',
            'code': 'P0T',
        })
        status_vals = {
            'year': 2026,
            'month': '1',
            'document_type_id': cls.document_type.id,
            'state': 'valid',
        }
        Status = cls.env['l10n.ve.cartelera.status']
        cls.status_a = Status.create(dict(status_vals, client_id=cls.client_a.id))
        cls.status_b = Status.create(dict(status_vals, client_id=cls.client_b.id))

        Evidence = cls.env['l10n.ve.cartelera.evidence']
        cls.evidence_a = Evidence.create({'cartelera_status_id': cls.status_a.id})
        cls.evidence_b = Evidence.create({'cartelera_status_id': cls.status_b.id})

        Retention = cls.env['l10n.retention']
        cls.retention_a = Retention.create({
            'company_id': cls.company_a.id,
            'name': 'P0-RET-A',
        })
        cls.retention_b = Retention.create({
            'company_id': cls.company_b.id,
            'name': 'P0-RET-B',
        })

        VatReturn = cls.env['l10n.ve.vat.return']
        cls.vat_return_a = VatReturn.create({
            'company_id': cls.company_a.id,
            'period_month': '2026-01',
        })
        cls.vat_return_b = VatReturn.create({
            'company_id': cls.company_b.id,
            'period_month': '2026-01',
        })

        Generate = cls.env['l10n.ve.vat.book.generate']
        cls.generate_a = Generate.create({
            'company_id': cls.company_a.id,
            'period_month': '2026-01',
            'book_type': 'both',
        })
        cls.generate_b = Generate.create({
            'company_id': cls.company_b.id,
            'period_month': '2026-01',
            'book_type': 'both',
        })

    def _as_company(self, model_name, company):
        return self.env[model_name].with_user(self.admin).with_context(
            allowed_company_ids=[company.id],
        )

    def _assert_isolated(self, model_name, record_a, record_b):
        in_a = self._as_company(model_name, self.company_a)
        in_b = self._as_company(model_name, self.company_b)
        self.assertIn(record_a, in_a.search([]))
        self.assertNotIn(record_b, in_a.search([]))
        self.assertIn(record_b, in_b.search([]))
        self.assertNotIn(record_a, in_b.search([]))

    def test_cartelera_status_isolated_by_company(self):
        self._assert_isolated('l10n.ve.cartelera.status', self.status_a, self.status_b)

    def test_cartelera_evidence_isolated_by_company(self):
        self._assert_isolated(
            'l10n.ve.cartelera.evidence', self.evidence_a, self.evidence_b,
        )

    def test_retention_isolated_by_company(self):
        self._assert_isolated('l10n.retention', self.retention_a, self.retention_b)

    def test_vat_return_isolated_by_company(self):
        self._assert_isolated(
            'l10n.ve.vat.return', self.vat_return_a, self.vat_return_b,
        )

    def test_vat_book_generate_isolated_by_company(self):
        self._assert_isolated(
            'l10n.ve.vat.book.generate', self.generate_a, self.generate_b,
        )

    def test_cartelera_company_id_is_related(self):
        self.assertEqual(self.status_a.company_id, self.company_a)
        self.assertEqual(self.status_b.company_id, self.company_b)
        self.assertEqual(self.evidence_a.company_id, self.company_a)
        self.assertEqual(self.evidence_b.company_id, self.company_b)

    def test_cross_company_read_is_denied(self):
        cases = [
            ('l10n.ve.cartelera.status', self.status_b),
            ('l10n.ve.cartelera.evidence', self.evidence_b),
            ('l10n.retention', self.retention_b),
            ('l10n.ve.vat.return', self.vat_return_b),
            ('l10n.ve.vat.book.generate', self.generate_b),
        ]
        for model_name, record in cases:
            with self.subTest(model=model_name):
                in_a = self._as_company(model_name, self.company_a)
                with self.assertRaises(AccessError):
                    in_a.browse(record.id).read(['id'])


@tagged('post_install', '-at_install')
class TestSecurityP0PortfolioIsolation(TransactionCase):
    """P0-01 residual: cartera de cartelera y ACL del contador en el libro."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.compliance_group = cls.env.ref(
            'l10n_ve_compliance_manager.l10n_ve_compliance_accountant'
        )
        base_user_group = cls.env.ref('base.group_user')

        def create_user(login, extra_groups):
            return cls.env['res.users'].create({
                'name': login,
                'login': login,
                'company_id': cls.company.id,
                'company_ids': [(6, 0, [cls.company.id])],
                'group_ids': [(6, 0, [base_user_group.id] + [
                    group.id for group in extra_groups
                ])],
            })

        cls.accountant_1 = create_user('p0_portfolio_a', [cls.compliance_group])
        cls.accountant_2 = create_user('p0_portfolio_b', [cls.compliance_group])
        cls.manager = create_user(
            'p0_portfolio_manager',
            [cls.env.ref('account.group_account_manager')],
        )

        partner_1 = cls.env['res.partner'].create({'name': 'P0 Portfolio Partner 1'})
        partner_2 = cls.env['res.partner'].create({'name': 'P0 Portfolio Partner 2'})
        Client = cls.env['l10n.ve.compliance.client']
        cls.client_1 = Client.create({
            'name': 'P0 Portfolio Client 1',
            'partner_id': partner_1.id,
            'company_id': cls.company.id,
            'accountant_id': cls.accountant_1.id,
        })
        cls.client_2 = Client.create({
            'name': 'P0 Portfolio Client 2',
            'partner_id': partner_2.id,
            'company_id': cls.company.id,
            'accountant_id': cls.accountant_2.id,
        })

        document_type = cls.env['l10n.ve.document.type'].create({
            'name': 'P0 Portfolio Document Type',
            'code': 'P0P',
        })
        status_vals = {
            'year': 2026,
            'month': '2',
            'document_type_id': document_type.id,
            'state': 'valid',
        }
        Status = cls.env['l10n.ve.cartelera.status']
        cls.status_1 = Status.create(dict(status_vals, client_id=cls.client_1.id))
        cls.status_2 = Status.create(dict(status_vals, client_id=cls.client_2.id))

        Evidence = cls.env['l10n.ve.cartelera.evidence']
        cls.evidence_1 = Evidence.create({'cartelera_status_id': cls.status_1.id})
        cls.evidence_2 = Evidence.create({'cartelera_status_id': cls.status_2.id})

    def test_accountant_cannot_see_other_portfolio_snapshots(self):
        """Un contador solo ve los snapshots de los clientes que tiene asignados."""
        Status = self.env['l10n.ve.cartelera.status'].with_user(self.accountant_1)
        record_ids = (self.status_1 + self.status_2).ids
        visible = Status.search([('id', 'in', record_ids)])
        self.assertIn(self.status_1, visible)
        self.assertNotIn(self.status_2, visible)
        with self.assertRaises(AccessError):
            self.status_2.with_user(self.accountant_1).read(['id'])

    def test_accountant_cannot_see_other_portfolio_evidence(self):
        """La evidencia hereda la cartera del snapshot al que pertenece."""
        Evidence = self.env['l10n.ve.cartelera.evidence'].with_user(self.accountant_1)
        record_ids = (self.evidence_1 + self.evidence_2).ids
        visible = Evidence.search([('id', 'in', record_ids)])
        self.assertIn(self.evidence_1, visible)
        self.assertNotIn(self.evidence_2, visible)
        with self.assertRaises(AccessError):
            self.evidence_2.with_user(self.accountant_1).read(['id'])

    def test_manager_still_sees_all_portfolios(self):
        """La regla de cartera es condicional y no bloquea al manager."""
        Status = self.env['l10n.ve.cartelera.status'].with_user(self.manager)
        record_ids = (self.status_1 + self.status_2).ids
        visible = Status.search([('id', 'in', record_ids)])
        self.assertEqual(set(visible.ids), set(record_ids))

    def test_compliance_accountant_can_read_and_create_vat_book_generate(self):
        """El grupo de contador recupera lectura y creación del generador de libro."""
        Generate = self.env['l10n.ve.vat.book.generate'].with_user(self.accountant_1)
        record = Generate.create({
            'company_id': self.company.id,
            'period_month': '2026-01',
            'book_type': 'both',
        })
        self.assertTrue(record.exists())
        visible = Generate.search([('id', '=', record.id)])
        self.assertEqual(visible.ids, [record.id])
        self.assertEqual(visible.read(['id'])[0]['id'], record.id)


@tagged('post_install', '-at_install')
class TestSecurityP0VatBookGenerateAcl(TransactionCase):
    """P0-02: el generador de libro ya no está abierto a todo usuario interno."""

    def _create_user(self, login, group_xmlids):
        return self.env['res.users'].create({
            'name': login,
            'login': login,
            'company_id': self.env.company.id,
            'company_ids': [(6, 0, [self.env.company.id])],
            'group_ids': [(6, 0, [self.env.ref(xmlid).id for xmlid in group_xmlids])],
        })

    def test_account_user_cannot_create_generate_record(self):
        billing = self._create_user('p0_billing', ['account.group_account_user'])
        with self.assertRaises(AccessError):
            self.env['l10n.ve.vat.book.generate'].with_user(billing).create({
                'company_id': self.env.company.id,
                'period_month': '2026-01',
                'book_type': 'both',
            })

    def test_account_manager_can_create_generate_record(self):
        manager = self._create_user('p0_manager', ['account.group_account_manager'])
        record = self.env['l10n.ve.vat.book.generate'].with_user(manager).create({
            'company_id': self.env.company.id,
            'period_month': '2026-01',
            'book_type': 'both',
        })
        self.assertTrue(record.exists())

    # --- Ola 4: aislamiento multi-compañía, cartera ISLR y ACL de 12 wizards (T-01..T-04) ---

    def test_import_log_company_isolation(self):
        """T-01 (AC-1): l10n.ve.import.log se aísla por company_id."""
        company_a = self.env.company
        company_b = self.env['res.company'].create({'name': 'Ola4 Co B Log'})
        user_a = self.env['res.users'].create({
            'name': 'Ola4 User A',
            'login': 'ola4_user_a_log',
            'company_id': company_a.id,
            'company_ids': [(6, 0, [company_a.id])],
            'group_ids': [(6, 0, [
                self.env.ref('base.group_user').id,
                self.env.ref('l10n_ve_compliance_manager.l10n_ve_compliance_accountant').id,
            ])],
        })
        Log = self.env['l10n.ve.import.log']
        log_a = Log.create({'company_id': company_a.id, 'import_type': 'client', 'file_name': 'a.xlsx'})
        log_b = Log.create({'company_id': company_b.id, 'import_type': 'client', 'file_name': 'b.xlsx'})

        visible = Log.with_user(user_a).search([('id', 'in', [log_a.id, log_b.id])])
        self.assertEqual(visible.ids, [log_a.id])
        with self.assertRaises(AccessError):
            log_b.with_user(user_a).read(['file_name'])

    def test_islr_reconciliation_line_accountant_and_admin_isolation(self):
        """T-02 (AC-2): líneas ISLR aisladas por cartera de contador; admin ve todas."""
        company = self.env.company
        acc_group = self.env.ref('l10n_ve_compliance_manager.l10n_ve_compliance_accountant')
        base_group = self.env.ref('base.group_user')
        acc_1 = self.env['res.users'].create({
            'name': 'Ola4 Acc 1',
            'login': 'ola4_acc_1',
            'company_id': company.id,
            'company_ids': [(6, 0, [company.id])],
            'group_ids': [(6, 0, [base_group.id, acc_group.id])],
        })
        acc_2 = self.env['res.users'].create({
            'name': 'Ola4 Acc 2',
            'login': 'ola4_acc_2',
            'company_id': company.id,
            'company_ids': [(6, 0, [company.id])],
            'group_ids': [(6, 0, [base_group.id, acc_group.id])],
        })
        p1 = self.env['res.partner'].create({'name': 'Ola4 P1'})
        p2 = self.env['res.partner'].create({'name': 'Ola4 P2'})
        Client = self.env['l10n.ve.compliance.client']
        c1 = Client.create({'name': 'Ola4 C1', 'partner_id': p1.id, 'company_id': company.id, 'accountant_id': acc_1.id})
        c2 = Client.create({'name': 'Ola4 C2', 'partner_id': p2.id, 'company_id': company.id, 'accountant_id': acc_2.id})

        Rec = self.env['l10n.ve.islr.reconciliation']
        r1 = Rec.create({'client_id': c1.id, 'company_id': company.id, 'fiscal_year': 2091})
        r2 = Rec.create({'client_id': c2.id, 'company_id': company.id, 'fiscal_year': 2091})
        Line = self.env['l10n.ve.islr.reconciliation.line']
        l1 = Line.create({'reconciliation_id': r1.id, 'category': 'income', 'label': 'Ingreso 1', 'amount_accounting': 100.0})
        l2 = Line.create({'reconciliation_id': r2.id, 'category': 'income', 'label': 'Ingreso 2', 'amount_accounting': 200.0})

        visible_acc1 = Line.with_user(acc_1).search([('id', 'in', [l1.id, l2.id])])
        self.assertEqual(visible_acc1.ids, [l1.id])
        with self.assertRaises(AccessError):
            l2.with_user(acc_1).read(['label'])

        visible_admin = Line.search([('id', 'in', [l1.id, l2.id])])
        self.assertEqual(set(visible_admin.ids), {l1.id, l2.id})

    def test_import_line_retention_invoice_company_scoped(self):
        """T-03 (AC-2): _validate_business en retention aísla búsqueda de factura a wizard.company_id."""
        company_a = self.env.company
        company_b = self.env['res.company'].create({'name': 'Ola4 Co B Ret'})
        journal_a = self.env['account.journal'].search([
            ('type', '=', 'purchase'), ('company_id', '=', company_a.id),
        ], limit=1)
        expense_a = self.env['account.account'].search([
            ('account_type', '=', 'expense'), ('company_ids', 'in', [company_a.id]),
        ], limit=1)
        partner_a = self.env['res.partner'].create({'name': 'Prov A Ola4', 'company_id': company_a.id})
        inv_a = self.env['account.move'].with_company(company_a).create({
            'move_type': 'in_invoice',
            'partner_id': partner_a.id,
            'journal_id': journal_a.id,
            'company_id': company_a.id,
            'ref': 'OLA4-FOREIGN-INV',
            'invoice_date': '2026-08-01',
            'invoice_line_ids': [(0, 0, {
                'name': 'Srv', 'quantity': 1, 'price_unit': 100.0, 'account_id': expense_a.id,
            })],
        })
        inv_a.action_post()

        wiz_b = self.env['l10n.ve.import.wizard'].create({
            'import_type': 'retention',
            'company_id': company_b.id,
        })
        line_foreign = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_b.id,
            'row_index': 1,
            'data': {'amount': 50.0, 'invoice_id': 'OLA4-FOREIGN-INV'},
        })
        self.assertFalse(line_foreign._validate_business())
        self.assertIn('Regla de negocio: factura no encontrada por ref', line_foreign.error_msg)

        journal_sale_a = self.env['account.journal'].search([
            ('type', '=', 'sale'), ('company_id', '=', company_a.id),
        ], limit=1)
        income_a = self.env['account.account'].search([
            ('account_type', '=', 'income'), ('company_ids', 'in', [company_a.id]),
        ], limit=1)
        sale_a = self.env['account.move'].with_company(company_a).create({
            'move_type': 'out_invoice',
            'partner_id': partner_a.id,
            'journal_id': journal_sale_a.id,
            'company_id': company_a.id,
            'ref': 'OLA4-OUT-INV',
            'invoice_date': '2026-08-02',
            'invoice_line_ids': [(0, 0, {
                'name': 'Venta', 'quantity': 1, 'price_unit': 100.0, 'account_id': income_a.id,
            })],
        })
        sale_a.action_post()

        wiz_a = self.env['l10n.ve.import.wizard'].create({
            'import_type': 'retention',
            'company_id': company_a.id,
        })
        line_out = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_a.id,
            'row_index': 1,
            'data': {'amount': 50.0, 'invoice_id': 'OLA4-OUT-INV'},
        })
        self.assertFalse(line_out._validate_business())
        self.assertIn('Regla de negocio: la factura debe ser in_invoice', line_out.error_msg)

    def test_wizard_models_acl_blocks_base_user_allows_accountant(self):
        """T-04 (AC-3): los 12 modelos wizard bloquean base.group_user y permiten contador/manager."""
        base_user = self._create_user('ola4_plain_base', ['base.group_user'])
        accountant = self._create_user(
            'ola4_acc_wiz', ['base.group_user', 'l10n_ve_compliance_manager.l10n_ve_compliance_accountant'],
        )
        manager = self._create_user('ola4_mgr_wiz', ['base.group_user', 'account.group_account_manager'])
        wizard_models = [
            'l10n.ve.obligation.payment.wizard',
            'l10n.ve.import.wizard',
            'l10n.ve.import.mapping',
            'l10n.ve.import.line',
            'l10n.ve.cartelera.evidence.wizard',
            'l10n.ve.physical.invoice.wizard',
            'l10n.ve.regenerate.confirm.wizard',
            'l10n.ve.vat.book.export.wizard',
            'l10n.ve.copy.calendar.wizard',
            'l10n.ve.digitize.wizard',
            'l10n.ve.digitize.line',
            'l10n.ve.digitize.batch.line',
        ]
        for model_name in wizard_models:
            with self.subTest(model=model_name):
                with self.assertRaises(AccessError):
                    self.env[model_name].with_user(base_user).check_access('create')
                for op in ('read', 'write', 'create', 'unlink'):
                    self.assertTrue(self.env[model_name].with_user(accountant).has_access(op))
                    self.assertTrue(self.env[model_name].with_user(manager).has_access(op))
