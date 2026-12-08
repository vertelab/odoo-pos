# -*- coding: utf-8 -*-
"""Scenarios from ``specs/table_payment/card_payment/spec.md``.

Stripe is mocked at the transport boundary (``_stripe_request``). The mock
exercises the flow, not the integration: nothing here proves the real API
accepts our payload. Task 4.2 stays blocked until it is run against a live
Terminal account.
"""
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestCardPayment(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        sek = cls.env.ref('base.SEK', raise_if_not_found=False)
        if sek and cls.company.currency_id != sek:
            cls.company.currency_id = sek
        cls.config = cls.env['pos.config'].create({
            'name': 'Card Test Shop',
            'table_payment_enabled': True,
        })
        # pos_cashregister_se creates the unit when the config is created.
        cls.unit = cls.config.registration_unit_id
        cls.unit.write({
            'name': 'Card Restaurant',
            'serial_number': 'SN-CARD-000000001',
            'control_unit_serial': 'CU-CARD-000000001',
        })
        cls.device = cls.env['pos.registration.device'].create({
            'name': 'Card terminal',
            'device_type': 'terminal',
            'unit_id': cls.unit.id,
            'config_id': cls.config.id,
            'hardware_id': 'HW-CARD',
        })
        cls.session = cls.env['pos.session'].create({
            'config_id': cls.config.id,
            'user_id': cls.env.uid,
        })

    def _payment(self, amount_bill=340.0):
        session = self.session
        order = self.env['pos.order'].create({
            'session_id': session.id,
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
    # Requirement: Payment at the table uses a physical card via Tap to Pay
    # ------------------------------------------------------------------
    def test_card_payment_succeeds(self):
        """Scenario: card payment at the table succeeds."""
        payment = self._payment(340.0)
        with patch.object(
                type(payment), '_stripe_request',
                return_value={'id': 'pi_test_340'}):
            intent_id = payment.action_create_payment_intent()
        self.assertEqual(intent_id, 'pi_test_340')
        self.assertEqual(payment.stripe_payment_intent_id, 'pi_test_340')

    def test_intent_is_created_for_sek_with_card_present(self):
        """The intent must be SEK, card_present, manual capture."""
        payment = self._payment(340.0)
        captured = {}

        def fake(method, path, payload=None):
            captured['path'] = path
            captured['payload'] = payload
            return {'id': 'pi_test_payload'}

        with patch.object(type(payment), '_stripe_request', side_effect=fake):
            payment.action_create_payment_intent()

        self.assertEqual(captured['path'], '/v1/payment_intents')
        self.assertEqual(captured['payload']['currency'], 'sek')
        self.assertEqual(captured['payload']['amount'], 34000)
        self.assertEqual(
            captured['payload']['payment_method_types[]'], 'card_present')
        self.assertEqual(captured['payload']['capture_method'], 'manual')

    def test_declined_card_leaves_no_capture(self):
        """Scenario: card is declined."""
        payment = self._payment(340.0)
        payment.action_fail()
        self.assertEqual(payment.state, 'failed')
        self.assertEqual(payment.control_code, False)

    def test_non_sek_order_is_refused(self):
        """Table payment is implemented for SEK only."""
        payment = self._payment(340.0)
        eur = self.env.ref('base.EUR', raise_if_not_found=False)
        if not eur:
            self.skipTest("EUR not available")
        payment.order_id.currency_id = eur
        with self.assertRaises(UserError) as ctx:
            payment.action_create_payment_intent()
        self.assertIn('sek only', str(ctx.exception).lower())

    # ------------------------------------------------------------------
    # Requirement: The payment is linked to the correct order
    # ------------------------------------------------------------------
    def test_payment_linked_to_table_order(self):
        """Scenario: payment is linked to the table's order."""
        payment = self._payment(340.0)
        self.assertEqual(payment.order_id.table_payment_ids, payment)
        self.assertEqual(payment.order_id.table_payment_state, 'none')

    def test_split_bill_creates_one_payment_per_guest(self):
        """Scenario: split bill creates one payment per guest."""
        first = self._payment(170.0)
        second = self._payment(170.0)
        self.assertNotEqual(first.id, second.id)
        # Both may be against the same order, but each has its own intent.
        with patch.object(type(first), '_stripe_request',
                          return_value={'id': 'pi_a'}):
            first.action_create_payment_intent()
        with patch.object(type(second), '_stripe_request',
                          return_value={'id': 'pi_b'}):
            second.action_create_payment_intent()
        self.assertNotEqual(first.stripe_payment_intent_id,
                            second.stripe_payment_intent_id)

    # ------------------------------------------------------------------
    # Requirement: No secret key in the client
    # ------------------------------------------------------------------
    def test_connection_token_is_fetched_from_backend(self):
        """Scenario: connection token is fetched from the backend."""
        Payment = self.env['pos.table.payment']
        with patch.object(
                type(Payment), '_stripe_request',
                return_value={'secret': 'pst_test_token'}) as mock:
            token = Payment.action_create_connection_token()
        self.assertEqual(token, 'pst_test_token')
        mock.assert_called_once()
        self.assertEqual(mock.call_args[0][1],
                         '/v1/terminal/connection_tokens')

    def test_missing_connection_token_is_an_error(self):
        """A client without a token cannot connect to a reader."""
        Payment = self.env['pos.table.payment']
        with patch.object(type(Payment), '_stripe_request',
                          return_value={}):
            with self.assertRaises(UserError):
                Payment.action_create_connection_token()

    def test_no_transport_raises(self):
        """The base transport refuses rather than pretending to charge."""
        payment = self._payment(340.0)
        with self.assertRaises(NotImplementedError):
            payment.action_create_payment_intent()
