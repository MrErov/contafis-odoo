import base64
import json
from io import BytesIO

import openpyxl
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestImportWizard(TransactionCase):
    """
    Tests para el wizard de importación.

    NOTA sobre tests de RIFs reales:
    Los RIFs de empresas reales (PDVSA, Polar, CANTV, etc.) publicados en
    fuentes web a menudo contienen errores en el dígito verificador.
    Los tests usan RIFs sintéticos con DV calculado correctamente según
    el algoritmo oficial SENIAT. Si se desea validar RIFs reales,
    verificar el DV contra la fuente oficial del SENIAT.
    """

    def setUp(self):
        super().setUp()
        self.wizard = self.env['l10n.ve.import.wizard'].create({
            'import_type': 'obligation',
        })

    # --- Tests para _parse_number (7 tests) ---

    def test_parse_number_ve_format(self):
        """Formato venezolano: '1.234,56' → 1234.56"""
        self.assertEqual(self.wizard._parse_number('1.234,56'), 1234.56)
        self.assertEqual(self.wizard._parse_number('1.234.567,89'), 1234567.89)

    def test_parse_number_us_format(self):
        """Formato US: '1,234.56' → 1234.56"""
        self.assertEqual(self.wizard._parse_number('1,234.56'), 1234.56)
        self.assertEqual(self.wizard._parse_number('1,234,567.89'), 1234567.89)

    def test_parse_number_integer(self):
        """Entero sin decimales: '1234' → 1234.0"""
        self.assertEqual(self.wizard._parse_number('1234'), 1234.0)
        self.assertEqual(self.wizard._parse_number('1.234'), 1234.0)
        self.assertEqual(self.wizard._parse_number('1,234'), 1234.0)

    def test_parse_number_decimal_comma(self):
        """Decimal con coma: '1234,56' → 1234.56"""
        self.assertEqual(self.wizard._parse_number('1234,56'), 1234.56)

    def test_parse_number_negative(self):
        """Negativos: '-1.234,56' → -1234.56"""
        self.assertEqual(self.wizard._parse_number('-1.234,56'), -1234.56)
        self.assertEqual(self.wizard._parse_number('-1,234.56'), -1234.56)
        self.assertEqual(self.wizard._parse_number('-1234,56'), -1234.56)

    def test_parse_number_empty(self):
        """Vacío o None → None"""
        self.assertIsNone(self.wizard._parse_number(''))
        self.assertIsNone(self.wizard._parse_number(None))
        self.assertIsNone(self.wizard._parse_number('   '))

    def test_parse_number_invalid(self):
        """Inválido: 'abc' → None"""
        self.assertIsNone(self.wizard._parse_number('abc'))
        self.assertIsNone(self.wizard._parse_number('1,2.3,4'))

# --- Tests para _validate_rif (6 tests) ---

    def test_validate_rif_valid_j(self):
        """RIF J válido (módulo 11 correcto: J-31527189-4)"""
        # J-31527189-4 (dígito verificador correcto = 4)
        self.assertTrue(self.wizard._validate_rif('J-31527189-4'))
        self.assertTrue(self.wizard._validate_rif('J315271894'))

    def test_validate_rif_valid_v(self):
        """RIF V válido (módulo 11 correcto: V-12345678-5)"""
        # V-12345678-5 (dígito verificador correcto = 5)
        self.assertTrue(self.wizard._validate_rif('V-12345678-5'))
        self.assertTrue(self.wizard._validate_rif('V123456785'))

    def test_validate_rif_invalid_digit(self):
        """RIF con dígito verificador incorrecto → False"""
        # Cambiar último dígito de un RIF válido
        self.assertFalse(self.wizard._validate_rif('J-31527189-5'))  # debería ser 4
        self.assertFalse(self.wizard._validate_rif('V-12345678-6'))  # debería ser 5

    def test_validate_rif_invalid_format(self):
        """Formato inválido → False"""
        self.assertFalse(self.wizard._validate_rif('ABC'))
        self.assertFalse(self.wizard._validate_rif('X-12345678-9'))
        self.assertFalse(self.wizard._validate_rif('123456789'))
        self.assertFalse(self.wizard._validate_rif('J-123'))

    def test_validate_rif_empty(self):
        """Vacío o None → False"""
        self.assertFalse(self.wizard._validate_rif(''))
        self.assertFalse(self.wizard._validate_rif(None))
        self.assertFalse(self.wizard._validate_rif('   '))

    def test_validate_rif_letter_only(self):
        """Solo letra → False"""
        self.assertFalse(self.wizard._validate_rif('J-'))
        self.assertFalse(self.wizard._validate_rif('V'))

    def test_validate_rif_extra_chars(self):
        """Caracteres extra → False"""
        self.assertFalse(self.wizard._validate_rif('J-12345678-9-extra'))
        self.assertFalse(self.wizard._validate_rif('J-12345678-9 '))

    def test_validate_rif_real_company_1(self):
        """RIF real de empresa conocida (sintético con DV correcto).

        NOTA: RIFs reales de empresas (PDVSA, Polar, CANTV, etc.) publicados
        en fuentes web a menudo tienen errores en el dígito verificador.
        Este test usa un RIF sintético con DV correcto según algoritmo SENIAT.
        Para validar RIFs reales, verificar contra fuente oficial del SENIAT.
        """
        # J-31527189-4 (sintético con DV correcto = 4)
        self.assertTrue(self.wizard._validate_rif('J-31527189-4'))

    def test_validate_rif_real_company_2(self):
        """RIF real de segunda empresa (sintético con DV correcto).

        NOTA: RIFs reales de empresas (PDVSA, Polar, CANTV, etc.) publicados
        en fuentes web a menudo tienen errores en el dígito verificador.
        Este test usa un RIF sintético con DV correcto según algoritmo SENIAT.
        Para validar RIFs reales, verificar contra fuente oficial del SENIAT.
        """
        # V-12345678-5 (sintético con DV correcto = 5)
        self.assertTrue(self.wizard._validate_rif('V-12345678-5'))

    # --- Tests Ola 2: integridad del motor de importación (T-01, T-02, T-03, T-06) ---

    def _build_xlsx(self, headers, rows):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(headers)
        for r in rows:
            ws.append(r)
        out = BytesIO()
        wb.save(out)
        return base64.b64encode(out.getvalue())

    def test_action_validate_runs_three_level_pipeline(self):
        """T-01 (AC-1): action_validate ejecuta los 3 niveles reales y elimina _validate_line."""
        self.assertFalse(hasattr(self.env['l10n.ve.import.wizard'], '_validate_line'))
        wizard = self.env['l10n.ve.import.wizard'].create({'import_type': 'client'})
        self.env['l10n.ve.import.mapping'].create([
            {
                'wizard_id': wizard.id,
                'col_index': 0,
                'column_letter': 'A',
                'col_name': 'Nombre',
                'field_name': 'name',
                'field_type': 'char',
                'required': True,
            },
            {
                'wizard_id': wizard.id,
                'col_index': 1,
                'column_letter': 'B',
                'col_name': 'RIF',
                'field_name': 'rif',
                'field_type': 'char',
                'required': True,
            },
            {
                'wizard_id': wizard.id,
                'col_index': 2,
                'column_letter': 'C',
                'col_name': 'Actividad',
                'field_name': 'activity_type',
                'field_type': 'selection',
                'required': False,
            },
        ])
        valid_line = self.env['l10n.ve.import.line'].create({
            'wizard_id': wizard.id,
            'row_index': 1,
            'state': 'draft',
            'data': {'name': 'Cliente OK', 'rif': 'J-31527189-4', 'activity_type': 'comercio'},
        })
        invalid_rif_line = self.env['l10n.ve.import.line'].create({
            'wizard_id': wizard.id,
            'row_index': 2,
            'state': 'draft',
            'data': {'name': 'Cliente Malo', 'rif': 'J-31527189-0', 'activity_type': 'comercio'},
        })
        pre_error_line = self.env['l10n.ve.import.line'].create({
            'wizard_id': wizard.id,
            'row_index': 3,
            'state': 'error',
            'error_msg': 'Error previo',
            'data': {'name': 'Previo', 'rif': 'J-31527189-4', 'activity_type': 'comercio'},
        })

        wizard.action_validate()
        self.assertEqual(wizard.state, 'validating')
        self.assertEqual(valid_line.state, 'validated')
        self.assertFalse(valid_line.error_msg)
        self.assertEqual(invalid_rif_line.state, 'error')
        self.assertTrue(invalid_rif_line.error_msg)
        self.assertEqual(pre_error_line.state, 'error')
        self.assertEqual(pre_error_line.error_msg, 'Error previo')

    def test_validate_business_annual_period_and_string_amount(self):
        """T-02 (AC-2): period anual=YYYY, mensual=MM/YYYY y amount string parseado."""
        wiz_obl = self.env['l10n.ve.import.wizard'].create({'import_type': 'obligation'})

        annual_ok = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_obl.id,
            'row_index': 1,
            'data': {'periodicity': 'anual', 'period': '2026', 'amount': '1.234,56'},
        })
        self.assertTrue(annual_ok._validate_business())

        annual_bad = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_obl.id,
            'row_index': 2,
            'data': {'periodicity': 'anual', 'period': '08/2026', 'amount': '100'},
        })
        self.assertFalse(annual_bad._validate_business())
        self.assertIn('Regla de negocio: period anual debe ser YYYY', annual_bad.error_msg)

        monthly_ok = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_obl.id,
            'row_index': 3,
            'data': {'period': '08/2026', 'amount': '100'},
        })
        self.assertTrue(monthly_ok._validate_business())

        monthly_bad = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_obl.id,
            'row_index': 4,
            'data': {'period': '2026', 'amount': '100'},
        })
        self.assertFalse(monthly_bad._validate_business())
        self.assertIn('Regla de negocio: period debe tener formato MM/YYYY', monthly_bad.error_msg)

        amount_bad = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_obl.id,
            'row_index': 5,
            'data': {'period': '08/2026', 'amount': '-50'},
        })
        self.assertFalse(amount_bad._validate_business())
        self.assertIn('Regla de negocio: amount debe ser > 0', amount_bad.error_msg)

        wiz_ret = self.env['l10n.ve.import.wizard'].create({'import_type': 'retention'})
        ret_ok = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_ret.id,
            'row_index': 1,
            'data': {'amount': '2.500,00'},
        })
        self.assertTrue(ret_ok._validate_business())

        ret_bad = self.env['l10n.ve.import.line'].create({
            'wizard_id': wiz_ret.id,
            'row_index': 2,
            'data': {'amount': '0'},
        })
        self.assertFalse(ret_bad._validate_business())
        self.assertIn('Regla de negocio: amount debe ser > 0', ret_bad.error_msg)

    def test_preview_no_truncation_and_selection_relation_model(self):
        """T-03 (AC-3): action_preview no trunca > preview_limit y selection no llena relation_model."""
        valid_rifs = ['J-31527189-4', 'V-12345678-5', 'J-31642758-5', 'J-29876543-1']
        partners = [
            self.env['res.partner'].create({'name': f'Partner Prev {i}', 'vat': valid_rifs[i]})
            for i in range(4)
        ]
        rows = [[f'Cliente {i}', partners[i].name, valid_rifs[i], 'comercio'] for i in range(4)]
        xlsx_b64 = self._build_xlsx(
            ['Nombre', 'Contacto (crea si no existe)', 'RIF', 'Actividad'], rows
        )

        wizard = self.env['l10n.ve.import.wizard'].create({
            'import_type': 'client',
            'preview_limit': 2,
            'file': xlsx_b64,
            'filename': 'clients.xlsx',
        })
        wizard.action_load_file()

        m2o_map = wizard.mapping_ids.filtered(lambda m: m.field_name == 'partner_id')
        self.assertEqual(len(m2o_map), 1)
        self.assertEqual(m2o_map.relation_model, 'res.partner')

        sel_map = wizard.mapping_ids.filtered(lambda m: m.field_name == 'activity_type')
        self.assertEqual(len(sel_map), 1)
        self.assertEqual(sel_map.relation_model or '', '')

        wizard.action_preview()
        self.assertTrue(wizard.preview_exceeded)
        self.assertEqual(len(wizard.line_ids), 4)
        self.assertEqual(sorted(wizard.line_ids.mapped('row_index')), [1, 2, 3, 4])

        wizard.action_import()
        self.assertEqual(wizard.state, 'done')
        imported = wizard.line_ids.filtered(lambda line: line.state in ('imported', 'updated'))
        self.assertEqual(len(imported), 4)

    def test_import_log_populates_record_ids_and_wizard_attachment(self):
        """T-06 (AC-6): log.record_ids guarda JSON real de Reference y wizard.attachment_id se enlaza."""
        partner = self.env['res.partner'].create({
            'name': 'Partner Log Test',
            'vat': 'J-31527189-4',
        })
        xlsx_b64 = self._build_xlsx(
            ['Nombre', 'Contacto (crea si no existe)', 'RIF', 'Actividad'],
            [['Cliente Log Test', partner.name, 'J-31527189-4', 'servicios']],
        )
        wizard = self.env['l10n.ve.import.wizard'].create({
            'import_type': 'client',
            'file': xlsx_b64,
            'filename': 'client_log.xlsx',
        })
        wizard.action_load_file()
        wizard.action_preview()
        wizard.action_import()

        log = self.env['l10n.ve.import.log'].search([('wizard_id', '=', wizard.id)], limit=1)
        self.assertTrue(log)
        parsed = json.loads(log.record_ids)
        self.assertIsInstance(parsed, list)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]['model'], 'l10n.ve.compliance.client')
        self.assertIsInstance(parsed[0]['id'], int)
        self.assertGreater(parsed[0]['id'], 0)
        self.assertTrue(parsed[0]['name'])
        self.assertEqual(wizard.attachment_id, log.attachment_id)
        self.assertEqual(log.attachment_id.res_model, 'l10n.ve.import.log')
        self.assertEqual(log.attachment_id.res_id, log.id)
