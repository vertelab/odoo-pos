# -*- coding: utf-8 -*-
"""Scenarios from ``specs/table_payment/control_code/spec.md``.

No registration without a control code. A fabricated code is the violation
SKVFS 2021:17 ch. 4 § 9 exists to prevent, so the guard is tested from both
directions: through the driver and through a direct ``write``.
"""
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestControlCode(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        sek = cls.env.ref('base.SEK', raise_if_not_found=False)
        if sek and cls.company.currency_id != sek:
            cls.company.currency_id = sek
        cls.config = cls.env['pos.config'].create({
            'name': 'Control Code Shop',
            'table_payment_enabled': True,
        })
        # pos_cashregister_se creates the unit when the config is created.
        cls.unit = cls.config.registration_unit_id
        cls.unit.write({
            'name': 'Control Restaurant',
            'serial_number': 'SN-CC-0000000001',
            'control_unit_serial': 'CU-CC-00000000010',
        })
        cls.device = cls.env['pos.registration.device'].create({
            'name': 'Control terminal',
            'device_type': 'terminal',
            'unit_id': cls.unit.id,
            'config_id': cls.config.id,
            'hardware_id': 'HW-CC',
        })
        cls.session = cls.env['pos.session'].create({
            'config_id': cls.config.id,
            'user_id': cls.env.uid,
        })

    def _payment(self, state='captured'):
        session = self.session
        order = self.env['pos.order'].create({
            'session_id': session.id,
            'company_id': self.company.id,
            'amount_total': 340.0,
            'amount_tax': 0.0,
            'amount_paid': 0.0,
            'amount_return': 0.0,
        })
        payment = self.env['pos.table.payment'].create({
            'order_id': order.id,
            'device_id': self.device.id,
            'amount_bill': 340.0,
            'payment_method': 'tap_to_pay',
        })
        if state == 'captured':
            payment.action_card_read()
            payment.action_capture(amount_tip=0.0)
        return payment

    # ------------------------------------------------------------------
    # Requirement: The control code is fetched from a unit or system
    # ------------------------------------------------------------------
    def test_control_code_from_control_unit(self):
        """Scenario: control code from a control unit (Type A)."""
        payment = self._payment()
        with patch.object(
                type(payment), '_table_payment_control_code',
                return_value='CC-TYPE-A-0001'):
            registered = payment.action_register_with_control_unit()
        self.assertTrue(registered)
        self.assertEqual(payment.state, 'registered')
        self.assertEqual(payment.control_code, 'CC-TYPE-A-0001')

    def test_control_code_from_control_system(self):
        """Scenario: control code from a control system (Type C)."""
        payment = self._payment()
        with patch.object(
                type(payment), '_table_payment_control_code',
                return_value='SIGN-TYPE-C-0001'):
            registered = payment.action_register_with_control_unit()
        self.assertTrue(registered)
        self.assertEqual(payment.control_code, 'SIGN-TYPE-C-0001')

    def test_receipt_data_carries_what_the_unit_needs(self):
        """The driver receives the fields a control unit signs."""
        payment = self._payment()
        data = payment._receipt_data_for_control_unit()
        for key in ('amount', 'currency', 'register_name',
                    'control_unit_serial', 'occurred_at'):
            self.assertIn(key, data)
        self.assertEqual(data['register_name'], self.unit.name)
        self.assertEqual(data['control_unit_serial'],
                         self.unit.control_unit_serial)

    # ------------------------------------------------------------------
    # Requirement: The control code is stored with the payment
    # ------------------------------------------------------------------
    def test_control_code_stored_on_payment(self):
        """Scenario: the control code is on the payment."""
        payment = self._payment()
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value='CC-STORED'):
            payment.action_register_with_control_unit()
        self.assertEqual(payment.control_code, 'CC-STORED')

    def test_control_code_in_journal_payload(self):
        """The journal payload carries the same code."""
        payment = self._payment()
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value='CC-PAYLOAD'):
            payment.action_register_with_control_unit()
        payload = payment._journal_payload()
        self.assertEqual(payload['control_code'], 'CC-PAYLOAD')
        self.assertEqual(payload['channel'], 'table_payment')

    # ------------------------------------------------------------------
    # Requirement: No registration without a control code
    # ------------------------------------------------------------------
    def test_registration_without_code_is_refused(self):
        """Scenario: registration without a code is refused."""
        payment = self._payment()
        with self.assertRaises(UserError) as ctx:
            payment.action_register(False)
        self.assertIn('control code', str(ctx.exception).lower())
        self.assertNotEqual(payment.state, 'registered')

    def test_fabricated_code_is_refused(self):
        """Scenario: a fabricated code is refused."""
        payment = self._payment()
        with self.assertRaises(UserError) as ctx:
            payment.write({'control_code': 'MADE-UP'})
        self.assertIn('cannot be set manually', str(ctx.exception).lower())

    def test_code_cannot_be_replaced(self):
        """A code is written once and never overwritten."""
        payment = self._payment()
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value='CC-FIRST'):
            payment.action_register_with_control_unit()
        with self.assertRaises(UserError):
            payment.with_context(table_payment_control_unit=True).write({
                'control_code': 'CC-SECOND'})

    def test_unreachable_unit_leaves_payment_pending(self):
        """No code means pending, not registered and not failed."""
        payment = self._payment()
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value=None):
            registered = payment.action_register_with_control_unit()
        self.assertFalse(registered)
        self.assertEqual(payment.state, 'pending_registration')
        self.assertFalse(payment.control_code)

    def test_no_driver_raises(self):
        """The base contract refuses instead of inventing a code."""
        payment = self._payment()
        with self.assertRaises(NotImplementedError):
            payment.action_register_with_control_unit()
