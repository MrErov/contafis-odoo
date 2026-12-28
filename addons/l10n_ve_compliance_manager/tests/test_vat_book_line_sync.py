from odoo.tests import TransactionCase, tagged

from .common import TaxGroupMixin


@tagged('post_install', '-at_install')
class TestVatBookLineSync(TaxGroupMixin, TransactionCase):

    def setUp(self):
        super().setUp()
        # Limpiar líneas de libro de IVA preexistentes para evitar conflictos de constraint único
        self.env['l10n.ve.vat.book.line'].search([]).unlink()
        self.partner = self.env['res.partner'].create({
            'name': 'Proveedor Test',
            'vat': 'J-12345678-9',
        })
        self.company = self.env.company
        self.country = self.env['res.country'].search([('code', '=', 'VE')], limit=1)
        if not self.country:
            self.country = self.env['res.country'].create({'name': 'Venezuela', 'code': 'VE'})
        self.company.account_fiscal_country_id = self.country

        # Create proper accounts for testing
        self.account_payable = self.env['account.account'].search([
            ('account_type', '=', 'liability_payable'),
            ('company_ids', 'in', [self.company.id]),
        ], limit=1)
        if not self.account_payable:
            self.account_payable = self.env['account.account'].create({
                'name': 'Cuentas por Pagar Test', 'code': '210000', 'account_type': 'liability_payable',
                'company_ids': [(6, 0, [self.company.id])],
            })

        self.account_expense = self.env['account.account'].search([
            ('account_type', '=', 'expense'),
            ('company_ids', 'in', [self.company.id]),
        ], limit=1)
        if not self.account_expense:
            self.account_expense = self.env['account.account'].create({
                'name': 'Gastos Test', 'code': '610000', 'account_type': 'expense',
                'company_ids': [(6, 0, [self.company.id])],
            })

        self.partner.property_account_payable_id = self.account_payable

        self.journal = self.env['account.journal'].search([
            ('type', '=', 'purchase'),
            ('company_id', '=', self.company.id),
        ], limit=1)
        if not self.journal:
            self.journal = self.env['account.journal'].create({
                'name': 'Compras Test', 'code': 'PURTEST', 'type': 'purchase',
                'company_id': self.company.id,
                'default_account_id': self.account_expense.id,
            })

        self.tax_group = self._get_or_create_tax_group()

        self.tax_general = self.env['account.tax'].search([
            ('amount_type', '=', 'percent'),
            ('amount', '=', 16.0),
            ('l10n_ve_tax_type', '=', 'general'),
            ('type_tax_use', '=', 'purchase'),
            ('company_id', '=', self.company.id),
        ], limit=1)
        if not self.tax_general:
            self.tax_general = self.env['account.tax'].create({
                'name': 'IVA General 16%',
                'amount_type': 'percent',
                'amount': 16.0,
                'l10n_ve_tax_type': 'general',
                'type_tax_use': 'purchase',
                'company_id': self.company.id,
                'tax_group_id': self.tax_group.id,
                'country_id': self.country.id,
            })

    def test_account_move_control_number_field(self):
        """Verifica que account.move tiene campo l10n_ve_control_number (Char, copy=False)."""
        model = self.env['account.move']
        field = model._fields.get('l10n_ve_control_number')
        self.assertIsNotNone(field, "Campo l10n_ve_control_number no existe en account.move")
        self.assertEqual(field.type, 'char', "l10n_ve_control_number debe ser Char")
        self.assertFalse(field.copy, "l10n_ve_control_number debe tener copy=False")

    def test_account_move_invoice_number_field(self):
        """account.move expone el número fiscal impreso (Char, copy=False)."""
        field = self.env['account.move']._fields.get('l10n_ve_invoice_number')
        self.assertIsNotNone(field, "Campo l10n_ve_invoice_number no existe en account.move")
        self.assertEqual(field.type, 'char')
        self.assertFalse(field.copy)

    def test_book_line_uses_fiscal_invoice_number(self):
        """El libro usa el número fiscal impreso, no el nombre interno de Odoo."""
        move = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-15',
            'journal_id': self.journal.id,
            'l10n_ve_invoice_number': '001-001-00001234',
            'l10n_ve_control_number': 'CTRL-004',
            'line_ids': [
                (0, 0, {
                    'name': 'Producto Test',
                    'account_id': self.account_expense.id,
                    'price_unit': 1000.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [self.tax_general.id])],
                }),
            ],
        })

        move._generate_vat_book_line()

        vbl = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(vbl.invoice_number, '001-001-00001234')
        self.assertEqual(vbl.control_number, 'CTRL-004')

    def test_post_invoice_generates_vat_book_line(self):
        """Verifica que _generate_vat_book_line() crea vat.book.line con source='odoo_invoice'."""
        # Crear factura de compra con tax general
        move = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-15',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-001',
            'line_ids': [
                (0, 0, {
                    'name': 'Producto Test',
                    'account_id': self.account_expense.id,
                    'price_unit': 1000.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [self.tax_general.id])],
                }),
            ],
        })

        # NO llamar action_post() - solo probar el método directamente
        move._generate_vat_book_line()

        # Verificar que se creó la línea
        vbl = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl), 1, "Debe existir 1 vat.book.line")
        self.assertEqual(vbl.account_move_id, move)
        self.assertEqual(vbl.source, 'odoo_invoice')
        self.assertEqual(vbl.book_type, 'purchase')
        self.assertEqual(vbl.operation_code, '33')
        self.assertGreater(vbl.base_general, 0)
        self.assertGreater(vbl.vat_general, 0)
        self.assertEqual(vbl.partner_id, self.partner)
        self.assertEqual(vbl.invoice_number, move.name or '')
        self.assertEqual(vbl.control_number, 'CTRL-001')
        self.assertEqual(vbl.period_month, '2026-08')
        self.assertEqual(vbl.company_id, self.company)

        # Verificar idempotencia: llamar 2 veces no duplica
        move._generate_vat_book_line()
        vbl2 = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl2), 1, "Segunda llamada no debe duplicar la línea")

    def test_post_regenerates_safely(self):
        """Verifica que action_post() llama a _generate_vat_book_line() y crea vbl."""
        move = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-15',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-002',
            'line_ids': [
                (0, 0, {
                    'name': 'Producto Test',
                    'account_id': self.account_expense.id,
                    'price_unit': 1000.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [self.tax_general.id])],
                }),
            ],
        })

        # action_post() debe crear la vbl automáticamente
        move.action_post()

        self.assertEqual(move.state, 'posted', "Factura debe estar posteada")
        self.assertGreater(move.amount_total, 0, "Total debe ser > 0")

        vbl = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl), 1, "Debe existir 1 vat.book.line tras post")
        self.assertEqual(vbl.source, 'odoo_invoice')
        self.assertEqual(vbl.book_type, 'purchase')
        self.assertEqual(vbl.operation_code, '33')

    def test_post_outside_ve_does_not_generate_vat_book_line(self):
        """Postear en una compañía fuera de Venezuela no genera líneas del libro."""
        other_country = self.env['res.country'].search([('code', '=', 'US')], limit=1)
        if not other_country:
            other_country = self.env['res.country'].create({'name': 'Estados Unidos', 'code': 'US'})
        self.company.account_fiscal_country_id = other_country

        other_group = self.env['account.tax.group'].create({
            'name': 'IVA US Test',
            'country_id': other_country.id,
        })
        tax_foreign = self.env['account.tax'].create({
            'name': 'IVA 16% (EEUU)',
            'amount_type': 'percent',
            'amount': 16.0,
            'l10n_ve_tax_type': 'general',
            'type_tax_use': 'purchase',
            'company_id': self.company.id,
            'tax_group_id': other_group.id,
            'country_id': other_country.id,
        })
        move = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-15',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-099',
            'line_ids': [
                (0, 0, {
                    'name': 'Producto Test',
                    'account_id': self.account_expense.id,
                    'price_unit': 1000.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [tax_foreign.id])],
                }),
            ],
        })
        move.action_post()

        self.assertEqual(move.state, 'posted', "Factura debe estar posteada")
        vbl = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertFalse(vbl, "No debe generarse vat.book.line fuera de Venezuela")

    def test_button_draft_deletes_odoo_lines(self):
        """Verifica que button_draft() borra solo source='odoo_invoice'."""
        move = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-15',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-003',
            'line_ids': [
                (0, 0, {
                    'name': 'Producto Test',
                    'account_id': self.account_expense.id,
                    'price_unit': 1000.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [self.tax_general.id])],
                }),
            ],
        })
        move.action_post()

        # Verificar vbl odoo_invoice creada
        vbl_odoo = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl_odoo), 1, "Debe existir 1 vbl odoo_invoice tras post")

        # Crear manualmente vbl con source='manual' vinculada al mismo move
        # Usar operation_code distinto para evitar constraint unique
        vbl_manual = self.env['l10n.ve.vat.book.line'].create({
            'book_type': 'purchase',
            'period_month': '2026-08',
            'partner_id': self.partner.id,
            'invoice_number': move.name,
            'control_number': 'CTRL-003-MANUAL',
            'operation_code': '30',  # no_credit/not_subject
            'base_not_subject': 500.0,
            'account_move_id': move.id,
            'source': 'manual',
            'company_id': self.company.id,
        })

        # Verificar que ambas existen
        self.assertEqual(
            self.env['l10n.ve.vat.book.line'].search_count([('account_move_id', '=', move.id)]),
            2, "Deben existir 2 vbl (odoo_invoice + manual)"
        )

        # button_draft()
        move.button_draft()

        # Verificar estado
        self.assertEqual(move.state, 'draft', "Factura debe estar en borrador")

        # Verificar que solo odoo_invoice fue borrada
        vbl_odoo_remaining = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl_odoo_remaining), 0, "vbl odoo_invoice debe ser borrada")

        vbl_manual_remaining = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'manual'),
        ])
        self.assertEqual(len(vbl_manual_remaining), 1, "vbl manual debe permanecer")
        self.assertEqual(vbl_manual_remaining.id, vbl_manual.id)

    def test_regenerate_confirm_wizard_flow(self):
        """Verifica flujo del wizard de confirmación para regenerar."""
        # Crear factura y postear
        move = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-15',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-004',
            'line_ids': [
                (0, 0, {
                    'name': 'Producto Test',
                    'account_id': self.account_expense.id,
                    'price_unit': 1000.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [self.tax_general.id])],
                }),
            ],
        })
        move.action_post()

        # Verificar vbl creada
        vbl = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl), 1)

        # Editar la vbl manualmente para marcar is_manually_modified=True
        vbl.write({'base_general': 1500.0})
        self.assertTrue(vbl.is_manually_modified, "vbl debe marcarse como editada manualmente")

        # Llamar action_regenerate_vat_book_line() - debe devolver acción para abrir wizard
        action = move.action_regenerate_vat_book_line()
        self.assertEqual(action['res_model'], 'l10n.ve.regenerate.confirm.wizard')
        self.assertEqual(action['target'], 'new')
        self.assertEqual(action['context']['default_move_id'], move.id)

        # Crear wizard y confirmar
        wizard = self.env['l10n.ve.regenerate.confirm.wizard'].create({
            'move_id': move.id,
        })
        wizard.action_confirm()

        # Verificar que vbl fue regenerada (is_manually_modified=False)
        # Buscar la nueva vbl (la anterior fue borrada y recreada)
        vbl_new = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl_new), 1, "Debe existir 1 vbl tras regeneración")
        self.assertFalse(vbl_new.is_manually_modified, "vbl debe regenerarse y is_manually_modified=False")
        self.assertEqual(vbl_new.base_general, 1000.0, "base_general debe volver al valor original")

        # Caso sin ediciones manuales: action_regenerate_vat_book_line() debe devolver notificación
        move2 = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-15',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-005',
            'line_ids': [
                (0, 0, {
                    'name': 'Producto Test 2',
                    'account_id': self.account_expense.id,
                    'price_unit': 500.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [self.tax_general.id])],
                }),
            ],
        })
        move2.action_post()

        action2 = move2.action_regenerate_vat_book_line()
        self.assertEqual(action2['tag'], 'display_notification')
        self.assertEqual(action2['params']['type'], 'success')

    def test_operation_code_matrix(self):
        """T-01 (AC-1): Verifica matrices completas de _get_operation_code y _get_operation_code_for_rate."""
        BookLine = self.env['l10n.ve.vat.book.line']

        purchase_expected = {
            'import': '31',
            'general': '33',
            'reduced': '333',
            'additional': '332',
            'no_credit': '30',
            'not_subject': '30',
            'exempt': '30',
            'non_contrib': '30',
            'unknown': '30',
        }
        for rate_type, expected in purchase_expected.items():
            self.assertEqual(
                BookLine._get_operation_code(rate_type, 'purchase'),
                expected,
                f"purchase/{rate_type}",
            )

        sale_expected = {
            'general': '42',
            'non_contrib': '42',
            'reduced': '443',
            'additional': '442',
            'import': '40',
            'no_credit': '40',
            'not_subject': '40',
            'exempt': '40',
            'unknown': '40',
        }
        for rate_type, expected in sale_expected.items():
            self.assertEqual(
                BookLine._get_operation_code(rate_type, 'sale'),
                expected,
                f"sale/{rate_type}",
            )

        for book_type, cases in (
            ('purchase', [(16, '33'), (8, '333'), (25, '332'), (0, '30'), (-5, '30')]),
            ('sale', [(16, '42'), (8, '443'), (25, '442'), (0, '40'), (-5, '40')]),
        ):
            for rate, expected in cases:
                self.assertEqual(
                    BookLine._get_operation_code_for_rate(rate, book_type),
                    expected,
                    f"{book_type}/rate={rate}",
                )

    def test_tax_operation_code_additional_parity(self):
        """T-02 (AC-1): _get_tax_operation_code delega los 8 l10n_ve_tax_type y mantiene paridad por tasa."""
        BookLine = self.env['l10n.ve.vat.book.line']
        Tax = self.env['account.tax']

        tax_types = (
            'general', 'reduced', 'additional', 'no_credit',
            'not_subject', 'exempt', 'non_contrib', 'import',
        )
        for ttype in tax_types:
            tax = Tax.create({
                'name': f'Test Tax {ttype}',
                'amount_type': 'percent',
                'amount': 16.0,
                'l10n_ve_tax_type': ttype,
                'type_tax_use': 'purchase',
                'company_id': self.company.id,
                'tax_group_id': self.tax_group.id,
                'country_id': self.country.id,
            })
            for book_type in ('purchase', 'sale'):
                self.assertEqual(
                    BookLine._get_tax_operation_code(tax, book_type),
                    BookLine._get_operation_code(ttype, book_type),
                    f"delegation {ttype}/{book_type}",
                )

        # Fallback por tasa cuando l10n_ve_tax_type no está definido y paridad con rate_type
        parity_cases = [
            (16.0, 'general'),
            (8.0, 'reduced'),
            (25.0, 'additional'),
            (0.0, 'not_taxed'),
        ]
        for amount, rate_type in parity_cases:
            tax = Tax.create({
                'name': f'Test Fallback {amount}',
                'amount_type': 'percent',
                'amount': amount,
                'l10n_ve_tax_type': False,
                'type_tax_use': 'purchase',
                'company_id': self.company.id,
                'tax_group_id': self.tax_group.id,
                'country_id': self.country.id,
            })
            for book_type in ('purchase', 'sale'):
                code = BookLine._get_tax_operation_code(tax, book_type)
                self.assertEqual(
                    code,
                    BookLine._get_operation_code_for_rate(amount, book_type),
                )
                self.assertEqual(
                    code,
                    BookLine._get_operation_code(rate_type, book_type),
                )

    def test_refunds_auto_book_lines_and_view_button(self):
        """T-06 (AC-4): Notas de crédito in_refund/out_refund generan líneas negativas y botón visible."""
        account_income = self.env['account.account'].search([
            ('account_type', '=', 'income'),
            ('company_ids', 'in', [self.company.id]),
        ], limit=1)
        if not account_income:
            account_income = self.env['account.account'].create({
                'name': 'Ingresos Test', 'code': '410099', 'account_type': 'income',
                'company_ids': [(6, 0, [self.company.id])],
            })
        account_receivable = self.env['account.account'].search([
            ('account_type', '=', 'asset_receivable'),
            ('company_ids', 'in', [self.company.id]),
        ], limit=1)
        if not account_receivable:
            account_receivable = self.env['account.account'].create({
                'name': 'CxC Test', 'code': '110099', 'account_type': 'asset_receivable',
                'company_ids': [(6, 0, [self.company.id])],
            })
        self.partner.property_account_receivable_id = account_receivable

        journal_sale = self.env['account.journal'].search([
            ('type', '=', 'sale'),
            ('company_id', '=', self.company.id),
        ], limit=1)
        if not journal_sale:
            journal_sale = self.env['account.journal'].create({
                'name': 'Ventas Test', 'code': 'SALTEST', 'type': 'sale',
                'company_id': self.company.id,
                'default_account_id': account_income.id,
            })
        tax_sale_16 = self.env['account.tax'].create({
            'name': 'IVA Venta 16% Refund',
            'amount_type': 'percent',
            'amount': 16.0,
            'l10n_ve_tax_type': 'general',
            'type_tax_use': 'sale',
            'company_id': self.company.id,
            'tax_group_id': self.tax_group.id,
            'country_id': self.country.id,
        })

        # 1) Compra in_refund con retención posted
        in_refund = self.env['account.move'].create({
            'move_type': 'in_refund',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-18',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-NC-PUR',
            'line_ids': [
                (0, 0, {
                    'name': 'Devolución Compra',
                    'account_id': self.account_expense.id,
                    'price_unit': 1000.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [self.tax_general.id])],
                }),
            ],
        })
        self.env['l10n.retention'].create({
            'partner_id': self.partner.id,
            'amount': 120.0,
            'currency_id': self.company.currency_id.id,
            'date': '2026-08-18',
            'invoice_id': in_refund.id,
            'state': 'posted',
            'company_id': self.company.id,
        })
        in_refund.action_post()

        vbl_in = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', in_refund.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl_in), 1)
        self.assertEqual(vbl_in.invoice_type, '03')
        self.assertEqual(vbl_in.book_type, 'purchase')
        self.assertEqual(vbl_in.base_general, -1000.0)
        self.assertEqual(vbl_in.vat_general, -160.0)
        self.assertEqual(vbl_in.total_with_vat, -1160.0)
        self.assertEqual(vbl_in.vat_retained, -120.0)

        # 2) Venta out_refund
        out_refund = self.env['account.move'].create({
            'move_type': 'out_refund',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-19',
            'journal_id': journal_sale.id,
            'l10n_ve_control_number': 'CTRL-NC-SAL',
            'line_ids': [
                (0, 0, {
                    'name': 'Devolución Venta',
                    'account_id': account_income.id,
                    'price_unit': 500.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [tax_sale_16.id])],
                }),
            ],
        })
        out_refund.action_post()

        vbl_out = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', out_refund.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl_out), 1)
        self.assertEqual(vbl_out.invoice_type, '03')
        self.assertEqual(vbl_out.book_type, 'sale')
        self.assertEqual(vbl_out.base_general, -500.0)
        self.assertEqual(vbl_out.vat_general, -80.0)
        self.assertEqual(vbl_out.total_with_vat, -580.0)

        # 3) Botón action_regenerate_vat_book_line en vista XML incluye los 4 move types
        view = self.env.ref('l10n_ve_compliance_manager.view_account_move_form_l10n_ve_retention')
        arch = view.arch or ''
        self.assertIn("in_refund", arch)
        self.assertIn("out_refund", arch)
        self.assertIn("state != 'posted'", arch)

    def test_generate_vat_book_line_company_isolation_and_non_ve_skip(self):
        """T-07 (AC-4): _generate_vat_book_line() respeta compañía y omite compañías no-VE sin borrar/crear."""
        us_country = self.env['res.country'].search([('code', '=', 'US')], limit=1)
        if not us_country:
            us_country = self.env['res.country'].create({'name': 'Estados Unidos', 'code': 'US'})

        # Compañía no-VE: _generate_vat_book_line retorna None y no crea ni borra líneas existentes
        self.company.account_fiscal_country_id = us_country
        move_non_ve = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-20',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-NONVE',
            'line_ids': [
                (0, 0, {
                    'name': 'Servicio US',
                    'account_id': self.account_expense.id,
                    'price_unit': 200.0,
                    'quantity': 1.0,
                }),
            ],
        })
        existing_line = self.env['l10n.ve.vat.book.line'].create({
            'book_type': 'purchase',
            'period_month': '2026-08',
            'partner_id': self.partner.id,
            'invoice_number': 'PRE-NONVE',
            'control_number': 'CTRL-PRE-NONVE',
            'operation_code': '30',
            'base_not_taxed': 200.0,
            'account_move_id': move_non_ve.id,
            'source': 'odoo_invoice',
            'company_id': self.company.id,
        })

        res = move_non_ve._generate_vat_book_line()
        self.assertIsNone(res)
        remaining = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move_non_ve.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(remaining, existing_line, "En compañía no-VE no debe borrar ni crear líneas")

        # Restaurar compañía principal a VE y probar aislamiento multi-compañía con with_company
        self.company.account_fiscal_country_id = self.country
        other_company = self.env['res.company'].sudo().create({
            'name': 'Otra Compañía Test',
            'country_id': us_country.id,
        })
        move_ve = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner.id,
            'invoice_date': '2026-08-21',
            'journal_id': self.journal.id,
            'l10n_ve_control_number': 'CTRL-ISO-VE',
            'line_ids': [
                (0, 0, {
                    'name': 'Producto VE',
                    'account_id': self.account_expense.id,
                    'price_unit': 300.0,
                    'quantity': 1.0,
                    'tax_ids': [(6, 0, [self.tax_general.id])],
                }),
            ],
        })
        # Invocar desde contexto de otra compañía
        move_ve.with_company(other_company)._generate_vat_book_line()
        vbl_ve = self.env['l10n.ve.vat.book.line'].search([
            ('account_move_id', '=', move_ve.id),
            ('source', '=', 'odoo_invoice'),
        ])
        self.assertEqual(len(vbl_ve), 1)
        self.assertEqual(vbl_ve.company_id, self.company)
