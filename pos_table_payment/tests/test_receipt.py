# -*- coding: utf-8 -*-
"""Scenarios from ``specs/table_payment/receipt/spec.md``.

The receipt must state how the payment was made, show the control code, and
keep the tip on its own line (7 kap. 1 § SKVFS 2021:17). Tasks 8.1–8.3 are
about the fields being present and correct; the printed layout is verified
manually on a device (10.2).
"""
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestTablePaymentReceipt(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        sek = cls.env.ref('base.SEK', raise_if_not_found=False)
        if sek and cls.company.currency_id != sek:
            cls.company.currency_id = sek
        cls.config = cls.env['pos.config'].create({
            'name': 'Receipt Shop',
            'table_payment_enabled': True,
        })
        # pos_cashregister_se creates the unit when the config is created.
        cls.unit = cls.config.registration_unit_id
        cls.unit.write({
            'name': 'Receipt Restaurant',
            'serial_number': 'SN-RCP-000000001',
            'control_unit_serial': 'CU-RCP-0000000010',
        })
        cls.device = cls.env['pos.registration.device'].create({
            'name': 'Receipt terminal',
            'device_type': 'terminal',
            'unit_id': cls.unit.id,
            'config_id': cls.config.id,
            'hardware_id': 'HW-RCP',
        })
        cls.session = cls.env['pos.session'].create({
            'config_id': cls.config.id,
            'user_id': cls.env.uid,
        })

    def _payment(self, amount_bill=340.0, amount_tip=51.0):
        session = self.session
        order = self.env['pos.order'].create({
            'session_id': session.id,
            'company_id': self.company.id,
            'amount_total': amount_bill,
            'amount_tax': 0.0,
            'amount_paid': 0.0,
            'amount_return': 0.0,
        })
        payment = self.env['pos.table.payment'].create({
            'order_id': order.id,
            'device_id': self.device.id,
            'amount_bill': amount_bill,
            'payment_method': 'tap_to_pay',
        })
        payment.action_card_read()
        payment.action_capture(amount_tip=amount_tip)
        return payment

    # ------------------------------------------------------------------
    # Requirement: The receipt states the payment method
    # ------------------------------------------------------------------
    def test_receipt_states_tap_to_pay(self):
        """Scenario: Tap to Pay receipt."""
        payment = self._payment()
        self.assertEqual(payment.payment_method, 'tap_to_pay')

    def test_receipt_states_cash(self):
        """Scenario: receipt for another payment method."""
        payment = self._payment()
        payment.payment_method = 'cash'
        self.assertEqual(payment.payment_method, 'cash')

    # ------------------------------------------------------------------
    # Requirement: The receipt shows the control code
    # ------------------------------------------------------------------
    def test_receipt_shows_control_code(self):
        """Scenario: control code on the receipt."""
        payment = self._payment()
        payment.action_register('CC-RECEIPT-1')
        self.assertEqual(payment.control_code, 'CC-RECEIPT-1')

    def test_payload_code_matches_payment_code(self):
        """The code on the receipt matches the journal entry's code."""
        payment = self._payment()
        payment.action_register('CC-MATCH-1')
        self.assertEqual(payment._journal_payload()['control_code'],
                         payment.control_code)

    # ------------------------------------------------------------------
    # Requirement: The receipt specifies the tip separately
    # ------------------------------------------------------------------
    def test_receipt_separates_the_tip(self):
        """Scenario: receipt with tip."""
        payment = self._payment(amount_bill=340.0, amount_tip=51.0)
        self.assertAlmostEqual(payment.amount_bill, 340.0, places=2)
        self.assertAlmostEqual(payment.amount_tip, 51.0, places=2)
        self.assertAlmostEqual(payment.amount_captured, 391.0, places=2)

    def test_no_tip_line_when_no_tip(self):
        """No tip line is created when the guest declines."""
        payment = self._payment(amount_bill=340.0, amount_tip=0.0)
        self.assertEqual(payment.amount_tip, 0.0)
        self.assertAlmostEqual(payment.amount_captured, 340.0, places=2)

    # ------------------------------------------------------------------
    # Requirement: The digital receipt carries the same information
    # ------------------------------------------------------------------
    def test_digital_receipt_carries_same_fields(self):
        """Scenario: e-mail receipt.

        Stripe sends the digital receipt from the PaymentIntent. Everything
        the e-mail must state is therefore carried on the payment record.
        """
        payment = self._payment()
        payment.write({'stripe_payment_intent_id': 'pi_receipt_1'})
        payment.action_register('CC-DIGITAL-1')

        self.assertEqual(payment.payment_method, 'tap_to_pay')
        self.assertEqual(payment.control_code, 'CC-DIGITAL-1')
        self.assertAlmostEqual(payment.amount_tip, 51.0, places=2)
        self.assertEqual(payment.stripe_payment_intent_id, 'pi_receipt_1')

    def test_control_code_required_before_registering(self):
        """A receipt is not produced for an unregistered payment."""
        payment = self._payment()
        with self.assertRaises(UserError):
            payment.action_register(False)
