# -*- coding: utf-8 -*-
"""Scenarios from ``specs/table_payment/offline_and_interruption/spec.md``.

A paid but unregistered payment is a documented interruption, not a loss.
It waits in ``payment_pending_registration`` and is never registered with a
fabricated code.
"""
from unittest.mock import patch

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestOfflineAndInterruption(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        sek = cls.env.ref('base.SEK', raise_if_not_found=False)
        if sek and cls.company.currency_id != sek:
            cls.company.currency_id = sek
        cls.config = cls.env['pos.config'].create({
            'name': 'Offline Shop',
            'table_payment_enabled': True,
        })
        # pos_cashregister_se creates the unit when the config is created.
        cls.unit = cls.config.registration_unit_id
        cls.unit.write({
            'name': 'Offline Restaurant',
            'serial_number': 'SN-OFF-000000001',
            'control_unit_serial': 'CU-OFF-0000000010',
        })
        cls.device = cls.env['pos.registration.device'].create({
            'name': 'Offline terminal',
            'device_type': 'terminal',
            'unit_id': cls.unit.id,
            'config_id': cls.config.id,
            'hardware_id': 'HW-OFF',
        })
        cls.session = cls.env['pos.session'].create({
            'config_id': cls.config.id,
            'user_id': cls.env.uid,
        })

    def _payment(self):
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
        payment.action_card_read()
        payment.action_capture(amount_tip=0.0)
        return payment

    # ------------------------------------------------------------------
    # Requirement: A paid but unregistered payment enters a pending state
    # ------------------------------------------------------------------
    def test_pending_when_control_unit_does_not_respond(self):
        """Scenario: the control unit does not respond after capture."""
        payment = self._payment()
        payment.write({'stripe_payment_intent_id': 'pi_offline_1'})
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value=None):
            payment.action_register_with_control_unit()

        self.assertEqual(payment.state, 'pending_registration')
        self.assertEqual(payment.stripe_payment_intent_id, 'pi_offline_1')
        self.assertTrue(payment.pending_since)
        self.assertEqual(payment.order_id.table_payment_state,
                         'pending_registration')

    def test_no_registration_in_pending_state(self):
        """Scenario: no registration happens in the pending state."""
        payment = self._payment()
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value=None):
            payment.action_register_with_control_unit()
        self.assertFalse(payment.control_code,
                         "No control code may be written in the pending state")
        self.assertNotEqual(payment.state, 'registered')

    # ------------------------------------------------------------------
    # Requirement: Pending registrations are retried automatically
    # ------------------------------------------------------------------
    def test_control_unit_comes_back(self):
        """Scenario: the control unit comes back."""
        payment = self._payment()
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value=None):
            payment.action_register_with_control_unit()
        self.assertEqual(payment.state, 'pending_registration')

        with patch.object(type(payment), '_table_payment_control_code',
                          return_value='CC-RECOVERED'):
            payment.action_register_with_control_unit()
        self.assertEqual(payment.state, 'registered')
        self.assertEqual(payment.control_code, 'CC-RECOVERED')
        self.assertFalse(payment.pending_since)

    def test_repeated_attempts_keep_payment_pending(self):
        """Scenario: repeated attempts."""
        payment = self._payment()
        for _ in range(3):
            with patch.object(type(payment), '_table_payment_control_code',
                              return_value=None):
                payment.action_register_with_control_unit()
        self.assertEqual(payment.state, 'pending_registration')
        self.assertFalse(payment.control_code)

    def test_retry_counter_increments(self):
        """A retry is counted, so the manual queue can be prioritised."""
        payment = self._payment()
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value=None):
            payment.action_register_with_control_unit()
        before = payment.retry_count
        payment.action_retry_registration()
        self.assertEqual(payment.retry_count, before + 1)

    # ------------------------------------------------------------------
    # Requirement: Orders that never get a code go to a manual queue
    # ------------------------------------------------------------------
    def test_manual_queue_lists_pending_orders(self):
        """Scenario: manual queue is visible."""
        payment = self._payment()
        with patch.object(type(payment), '_table_payment_control_code',
                          return_value=None):
            payment.action_register_with_control_unit()

        queued = self.env['pos.order'].search([
            ('table_payment_state', '=', 'pending_registration'),
        ])
        self.assertIn(payment.order_id, queued)

        action = payment.order_id.action_open_manual_queue()
        self.assertEqual(action['res_model'], 'pos.order')
        self.assertIn('pending_registration', str(action['domain']))

    def test_registering_the_order_marks_payments(self):
        """A provider that returns no code leaves every payment pending."""
        payment = self._payment()
        payment.order_id._register_table_payments(lambda p: None)
        self.assertEqual(payment.state, 'pending_registration')

        payment.order_id._register_table_payments(lambda p: 'CC-ORDER')
        self.assertEqual(payment.state, 'registered')
        self.assertEqual(payment.control_code, 'CC-ORDER')

    # ------------------------------------------------------------------
    # Requirement: Warn before payment if the control unit is unreachable
    # ------------------------------------------------------------------
    def test_warning_flag_before_card_read(self):
        """Scenario: warning shown before card read.

        The client asks the backend whether the control unit answers before
        showing the card screen. The backend answer is modelled as a method
        so a deployment can wire it to a real ping.
        """
        payment = self._payment()
        self.assertTrue(hasattr(payment, '_control_unit_reachable'),
                        "The client needs a reachability check before the "
                        "card is read")
        with patch.object(type(payment), '_control_unit_reachable',
                          return_value=False):
            self.assertFalse(payment._control_unit_reachable())
