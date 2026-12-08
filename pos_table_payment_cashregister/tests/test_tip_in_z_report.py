# -*- coding: utf-8 -*-
"""Task 5.5 — the tip is its own line in the Z-dagrapport.

``pos_cashregister_se`` computes the Z-report and leaves ``tip_total`` at
zero. The bridge fills it from the table payments, so the tip appears under
its own heading and does not move the sales total or the VAT fields
(SKVFS 2021:17 ch. 7 § 3).
"""
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestTipInZReport(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        sek = cls.env.ref('base.SEK', raise_if_not_found=False)
        if sek and cls.company.currency_id != sek:
            cls.company.currency_id = sek

        cls.config = cls.env['pos.config'].create({
            'name': 'Z Tip Restaurant',
            'table_payment_enabled': True,
        })
        # pos_cashregister_se creates the unit when the config is created.
        cls.unit = cls.config.registration_unit_id
        cls.unit.write({
            'name': 'Z Tip Restaurant',
            'serial_number': 'SN-ZTIP-00000001',
            'control_unit_serial': 'CU-ZTIP-000000010',
        })
        cls.device = cls.env['pos.registration.device'].create({
            'name': 'Z tip terminal',
            'device_type': 'terminal',
            'unit_id': cls.unit.id,
            'config_id': cls.config.id,
            'hardware_id': 'HW-ZTIP',
        })

        cls.tax_25 = cls.env['account.tax'].create({
            'name': 'Moms 25%',
            'amount': 25.0,
            'amount_type': 'percent',
            'type_tax_use': 'sale',
            'price_include_override': 'tax_included',
        })
        cls.cash_method = cls.env['pos.payment.method'].create({
            'name': 'Kontant',
            'is_cash_count': True,
            'journal_id': cls.env['account.journal'].search(
                [('type', '=', 'cash'),
                 ('company_id', '=', cls.env.company.id)], limit=1).id,
        })
        cls.config.write({
            'payment_method_ids': [(6, 0, cls.cash_method.ids)],
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Z Tip Dish',
            'list_price': 340.0,
            'available_in_pos': True,
            'taxes_id': [(6, 0, cls.tax_25.ids)],
        })

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _paid_order(self, session):
        """A paid order of 340 kr incl. 25 % VAT, the way the POS sends it."""
        order = self.env['pos.order'].create({
            'session_id': session.id,
            'lines': [(0, 0, {
                'product_id': self.product.id,
                'qty': 1.0,
                'price_unit': self.product.list_price,
                'tax_ids': [(6, 0, self.product.taxes_id.ids)],
                'price_subtotal': 0.0,
                'price_subtotal_incl': 0.0,
            })],
            'amount_tax': 0.0,
            'amount_total': 0.0,
            'amount_paid': 0.0,
            'amount_return': 0.0,
        })
        for line in order.lines:
            subtotal_incl = line.qty * line.price_unit
            line.write({
                'price_subtotal': subtotal_incl / (1 + 0.25),
                'price_subtotal_incl': subtotal_incl,
            })
        order.write({
            'amount_total': sum(order.lines.mapped('price_subtotal_incl')),
            'amount_tax': sum(order.lines.mapped('price_subtotal_incl'))
            - sum(order.lines.mapped('price_subtotal')),
        })
        self.env['pos.payment'].create({
            'pos_order_id': order.id,
            'payment_method_id': self.cash_method.id,
            'amount': order.amount_total,
        })
        order.write({'amount_paid': order.amount_total, 'state': 'paid'})
        return order

    def _registered_payment(self, order, tip):
        payment = self.env['pos.table.payment'].create({
            'order_id': order.id,
            'device_id': self.device.id,
            'amount_bill': order.amount_total,
            'payment_method': 'tap_to_pay',
        })
        payment.action_card_read()
        payment.action_capture(amount_tip=tip)
        payment.action_register('CC-ZTIP-0001')
        return payment

    def _close_session(self, session):
        return self._paid_order(session)

    # ------------------------------------------------------------------
    # Requirement: Tip appears separately in the Z report
    # ------------------------------------------------------------------
    def test_tip_is_its_own_row_in_z_report(self):
        """Scenario: tip appears separately in the Z report."""
        session = self.env['pos.session'].create({
            'config_id': self.config.id,
            'user_id': self.env.uid,
        })
        order = self._close_session(session)
        self._registered_payment(order, tip=51.0)

        session.action_pos_session_closing_control()

        report = self.env['pos.report.z'].search([
            ('session_id', '=', session.id)], limit=1)
        self.assertTrue(report, "A Z report is created when the session closes")

        # The tip is reported under its own heading ...
        self.assertAlmostEqual(report.tip_total, 51.0, places=2,
                               msg="The tip must be shown as its own line")
        # ... and does not move the sales total (ch. 7 § 3).
        self.assertAlmostEqual(report.total_sales, 340.0, places=2,
                               msg="The tip must not be part of the sales total")

    def test_tip_does_not_move_vat_fields(self):
        """Scenario: VAT fields are unaffected by the tip."""
        session = self.env['pos.session'].create({
            'config_id': self.config.id,
            'user_id': self.env.uid,
        })
        order = self._close_session(session)
        self._registered_payment(order, tip=51.0)

        session.action_pos_session_closing_control()

        report = self.env['pos.report.z'].search([
            ('session_id', '=', session.id)], limit=1)
        vat_line = report.line_ids.filtered(lambda l: l.line_type == 'tax')
        self.assertTrue(vat_line, "The Z report must carry a VAT breakdown")
        self.assertAlmostEqual(sum(vat_line.mapped('amount')), 68.0, places=2,
                               msg="VAT is 25 % of 340 kr, never of 391 kr")

    def test_pending_tip_is_not_in_the_z_report(self):
        """A tip on an unregistered payment is not a registered sale."""
        session = self.env['pos.session'].create({
            'config_id': self.config.id,
            'user_id': self.env.uid,
        })
        order = self._close_session(session)
        payment = self.env['pos.table.payment'].create({
            'order_id': order.id,
            'device_id': self.device.id,
            'amount_bill': order.amount_total,
            'payment_method': 'tap_to_pay',
        })
        payment.action_card_read()
        payment.action_capture(amount_tip=51.0)
        payment.action_mark_pending()

        tip_total = self.env['pos.report.z']._table_payment_tip_total(session)
        self.assertAlmostEqual(tip_total, 0.0, places=2,
                               msg="A tip waiting for a control code is not "
                                   "yet in the journal memory")
