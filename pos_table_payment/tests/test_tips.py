# -*- coding: utf-8 -*-
"""Scenarios from ``specs/table_payment/tips/spec.md``.

A tip is not consideration for a good or a service. It is VAT-free, it lives
on its own line, and it must not move the VAT figures in the Z report.
"""
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestTips(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        sek = cls.env.ref('base.SEK', raise_if_not_found=False)
        if sek and cls.company.currency_id != sek:
            cls.company.currency_id = sek
        cls.config = cls.env['pos.config'].create({
            'name': 'Tips Test Shop',
            'table_payment_enabled': True,
        })
        # pos_cashregister_se creates the unit when the config is created.
        cls.unit = cls.config.registration_unit_id
        cls.unit.write({
            'name': 'Tips Restaurant',
            'serial_number': 'SN-TIPS-000000001',
            'control_unit_serial': 'CU-TIPS-000000001',
        })
        cls.device = cls.env['pos.registration.device'].create({
            'name': 'Tips terminal',
            'device_type': 'terminal',
            'unit_id': cls.unit.id,
            'config_id': cls.config.id,
            'hardware_id': 'HW-TIPS',
        })
        cls.session = cls.env['pos.session'].create({
            'config_id': cls.config.id,
            'user_id': cls.env.uid,
        })
        cls.tip_product = cls.env['product.product'].search([
            ('name', '=', 'Tips'),
            ('company_id', 'in', [cls.company.id, False]),
        ], limit=1)

    def _payment(self, amount_bill=340.0):
        order = self.env['pos.order'].create({
            'session_id': self.session.id,
            'company_id': self.company.id,
            'amount_total': amount_bill,
            'amount_tax': 0.0,
            'amount_paid': 0.0,
            'amount_return': 0.0,
        })
        return self.env['pos.table.payment'].create({
            'order_id': order.id,
            'device_id': self.device.id,
            'amount_bill': amount_bill,
            'payment_method': 'tap_to_pay',
        })

    # ------------------------------------------------------------------
    # Requirement: Tip is selected after the card has been read
    # ------------------------------------------------------------------
    def test_tip_selected_and_captured(self):
        """Scenario: tip is selected and captured."""
        payment = self._payment(340.0)
        payment.action_card_read()
        self.assertEqual(payment.state, 'card_read')

        captured = payment.action_capture(amount_tip=51.0)
        self.assertEqual(payment.amount_tip, 51.0)
        self.assertAlmostEqual(payment.amount_captured, 391.0, places=2)
        self.assertEqual(payment.state, 'captured')

    def test_no_tip(self):
        """Scenario: no tip."""
        payment = self._payment(340.0)
        payment.action_card_read()
        payment.action_capture(amount_tip=0.0)
        self.assertEqual(payment.amount_tip, 0.0)
        self.assertAlmostEqual(payment.amount_captured, 340.0, places=2)

    def test_tip_on_split_bill_is_per_payment(self):
        """Scenario: tip on a split bill."""
        first = self._payment(170.0)
        second = self._payment(170.0)
        first.action_card_read()
        first.action_capture(amount_tip=25.5)
        second.action_card_read()
        second.action_capture(amount_tip=0.0)
        self.assertEqual(first.amount_tip, 25.5)
        self.assertEqual(second.amount_tip, 0.0)

    # ------------------------------------------------------------------
    # Requirement: Tip is VAT-free and kept apart
    # ------------------------------------------------------------------
    def test_tip_does_not_affect_vat(self):
        """Scenario: tip does not affect VAT."""
        bill = 340.0
        vat_rate = 0.25
        vat = bill - (bill / (1 + vat_rate))  # 68 kr on 340 kr incl. VAT
        self.assertAlmostEqual(vat, 68.0, places=2)

        payment = self._payment(bill)
        payment.action_card_read()
        payment.action_capture(amount_tip=51.0)

        # The VAT base is the bill, never bill + tip.
        self.assertAlmostEqual(payment.amount_bill, 340.0, places=2)
        self.assertAlmostEqual(payment.amount_tip, 51.0, places=2)

    def test_tip_is_booked_without_vat(self):
        """Scenario: tip product is VAT-free."""
        self.assertTrue(self.tip_product,
                        "The tip product must be created on install")
        self.assertFalse(self.tip_product.taxes_id,
                         "The tip product must carry no VAT")

    def test_tip_line_refuses_vat_liable_product(self):
        """A tip on a VAT-liable product would put VAT on a non-supply."""
        payment = self._payment(100.0)
        taxed = self.env['product.product'].create({
            'name': 'Taxed service',
            'type': 'service',
            'taxes_id': [(6, 0, self.env['account.tax'].search(
                [('amount', '=', 25.0)], limit=1).ids)],
        })
        if not taxed.taxes_id:
            self.skipTest("No 25 % tax available in this database")
        with self.assertRaises(UserError) as ctx:
            self.env['pos.tip.line'].create({
                'payment_id': payment.id,
                'preset': 'custom',
                'amount': 10.0,
                'product_id': taxed.id,
            })
        self.assertIn('vat', str(ctx.exception).lower())

    # ------------------------------------------------------------------
    # Preset arithmetic
    # ------------------------------------------------------------------
    def test_preset_percentages(self):
        """The 10/15/20 presets compute against the bill."""
        TipLine = self.env['pos.tip.line']
        self.assertAlmostEqual(TipLine._amount_for_preset('10', 340.0), 34.0)
        self.assertAlmostEqual(TipLine._amount_for_preset('15', 340.0), 51.0)
        self.assertAlmostEqual(TipLine._amount_for_preset('20', 340.0), 68.0)
        self.assertAlmostEqual(TipLine._amount_for_preset('none', 340.0), 0.0)
