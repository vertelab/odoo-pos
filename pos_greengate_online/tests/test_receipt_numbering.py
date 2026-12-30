# -*- coding: utf-8 -*-
##############################################################################
#
#    GreenGate Online POS Integration
#    Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
##############################################################################
"""Tests for the shared receipt numbering.

A Swedish cash register must number its kassakvitton in an unbroken series
(7 kap. 1 § SKVFS 2021:17) and the same number is what GreenGate gets as
``ReceiptId`` — the cash register's number is the master. These tests cover
the two halves of that contract:

* the number quoted to GreenGate is the number the kassakvitto ends up with,
* the API log is linked to the order it belongs to (it used to be orphaned),
* the config counter is still used when no cash register owns the series
  (installs that run this module on its own).
"""
from unittest.mock import patch

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

FAKE_RESPONSE = (
    '<?xml version="1.0" encoding="ISO-8859-1"?>'
    '<RegisterReceiptResponse xmlns="http://www.retailinnovation.se/xccsp">'
    '<type>RegisterReceiptResponse</type><data><RegisterResult>'
    '<Code>SIG-1</Code><UnitId>RIHTT000000000000</UnitId>'
    '<UnitMainStatus>0</UnitMainStatus>'
    '<UnitStorageStatus>0</UnitStorageStatus>'
    '</RegisterResult></data></RegisterReceiptResponse>'
)

POST_PATH = ('odoo.addons.pos_greengate_online.models.greengate_api_log'
             '.GreenGateApiLog._post_to_greengate')


def _fake_post(log, payload):
    """Stand in for the GreenGate HTTP call."""
    log.status_code = '200'
    log.response = FAKE_RESPONSE


class GreenGateTestBase(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.write({
            'vat': '556012345601',
            'company_registry': '556012-3456',
        })
        cls.config = cls.env['pos.config'].create({
            'name': 'GreenGate Testkassa',
            'use_greengate': True,
            'greengate_mode': 'test',
            'greengate_pos_id': 'TEST01',
            'greengate_username': 'TEST015560123456',
            'greengate_password': 'TEST015560123456',
            'sales_street': 'Storgatan 12',
            'sales_zip': '111 22',
            'sales_city': 'Stockholm',
        })
        cls.unit = cls.config.registration_unit_id
        cls.unit.write({
            'control_unit_serial': 'CU-12345600000001',
            'model_designation': 'Odoo POS SE',
            'serial_number': 'PENDING-1',
        })
        cls.tax = cls.env['account.tax'].create({
            'name': 'Moms 25%', 'amount': 25.0, 'amount_type': 'percent',
            'type_tax_use': 'sale', 'price_include_override': 'tax_included',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Kaffebryggare', 'list_price': 500.0, 'type': 'consu',
            'available_in_pos': True, 'taxes_id': [(6, 0, cls.tax.ids)],
        })
        journal = cls.env['account.journal'].create({
            'name': 'Kassa', 'code': 'GGK1', 'type': 'cash',
            'company_id': cls.company.id,
        })
        cls.cash = cls.env['pos.payment.method'].create({
            'name': 'Kontant', 'is_cash_count': True, 'journal_id': journal.id,
        })
        cls.config.write({'payment_method_ids': [(6, 0, cls.cash.ids)]})

    def _payload(self, session, uuid):
        """The shape the frontend sends to the signature endpoint."""
        return {
            'uuid': uuid,
            'session_id': session.id,
            'amount_total': 500.0,
            'amount_tax': 100.0,
            'lines': [
                [0, 0, {
                    'price_subtotal': 400.0,
                    'tax_ids': [[6, 0, self.tax.ids]],
                }],
            ],
        }

    def _make_order(self, session, uuid):
        order = self.env['pos.order'].create({
            'session_id': session.id,
            'uuid': uuid,
            'lines': [(0, 0, {
                'product_id': self.product.id,
                'qty': 1,
                'price_unit': 500.0,
                'tax_ids': [(6, 0, self.tax.ids)],
                'price_subtotal': 400.0,
                'price_subtotal_incl': 500.0,
            })],
            'amount_tax': 100.0, 'amount_total': 500.0,
            'amount_paid': 0.0, 'amount_return': 0.0,
        })
        self.env['pos.payment'].create({
            'pos_order_id': order.id,
            'payment_method_id': self.cash.id,
            'amount': 500.0,
        })
        order.write({'amount_paid': 500.0})
        return order


@tagged('post_install', '-at_install')
class TestGreenGateReceiptNumbering(GreenGateTestBase):

    def _next_number(self):
        """The next kassakvitto number in the unbroken series."""
        seq = self.unit.receipt_sequence_id
        seq.invalidate_recordset(['number_next'])
        return int(seq.number_next)

    @patch(POST_PATH, new=_fake_post)
    def test_receipt_id_is_the_next_kassakvitto_number(self):
        """Scenario: ReceiptId == kassakvitto number, not the config counter."""
        session = self.env['pos.session'].create({'config_id': self.config.id})
        expected = self._next_number()
        counter_before = self.config.greengate_receipt_id

        self.env['pos.order'].register_greengate_signature_from_ui(
            self._payload(session, 'uuid-numbering-1'))

        log = self.env['greengate.api.log'].search(
            [('order_uuid', '=', 'uuid-numbering-1')], limit=1)
        self.assertEqual(
            log.greengate_receipt_id, expected,
            "GreenGate ska få kassakvittoserienas nummer som ReceiptId")
        self.assertEqual(
            self.config.greengate_receipt_id, counter_before,
            "Den egna räknaren ska inte röras när kassaregistret äger serien")

    @patch(POST_PATH, new=_fake_post)
    def test_quoting_the_number_does_not_consume_it(self):
        """Scenario: ett avbrutet utkast får inte lämna en lucka i serien."""
        session = self.env['pos.session'].create({'config_id': self.config.id})
        expected = self._next_number()

        self.env['pos.order'].register_greengate_signature_from_ui(
            self._payload(session, 'uuid-gap-1'))

        self.assertEqual(
            self._next_number(), expected,
            "Numret ska bara läsas, inte förbrukas, innan försäljningen är klar")

    @patch(POST_PATH, new=_fake_post)
    def test_log_is_linked_to_the_order(self):
        """Scenario: API-loggen får sin order — den blev föräldralös förut."""
        session = self.env['pos.session'].create({'config_id': self.config.id})
        uuid = 'uuid-link-1'

        self.env['pos.order'].register_greengate_signature_from_ui(
            self._payload(session, uuid))
        order = self._make_order(session, uuid)
        order.action_pos_order_paid()

        log = self.env['greengate.api.log'].search(
            [('order_uuid', '=', uuid)], limit=1)
        self.assertEqual(
            log.pos_order_id, order,
            "Loggen ska kopplas till ordern vid validering")
        self.assertEqual(
            order.greengate_receipt_id, log.greengate_receipt_id,
            "Ordern ska bära samma ReceiptId som loggen")

    @patch(POST_PATH, new=_fake_post)
    def test_kassakvitto_gets_the_quoted_number(self):
        """Scenario: kassakvittots löpnummer == ReceiptId."""
        session = self.env['pos.session'].create({'config_id': self.config.id})
        uuid = 'uuid-receipt-1'

        self.env['pos.order'].register_greengate_signature_from_ui(
            self._payload(session, uuid))
        order = self._make_order(session, uuid)
        order.action_pos_order_paid()

        receipt = self.env['pos.receipt'].search(
            [('order_id', '=', order.id)], limit=1)
        self.assertTrue(receipt, "Ett kassakvitto ska vara framställt")
        self.assertEqual(
            receipt.sequence, order.greengate_receipt_id,
            "Kassakvittots löpnummer ska vara samma nummer som GreenGates "
            "ReceiptId")

    @patch(POST_PATH, new=_fake_post)
    def test_series_moved_before_validation_is_realigned(self):
        """Scenario: serien har flyttat sig sedan signaturen begärdes."""
        session = self.env['pos.session'].create({'config_id': self.config.id})
        uuid = 'uuid-realign-1'

        self.env['pos.order'].register_greengate_signature_from_ui(
            self._payload(session, uuid))

        # A parallel draft took the quoted number first.
        seq = self.unit.receipt_sequence_id
        seq.invalidate_recordset(['number_next'])
        seq.next_by_id()

        order = self._make_order(session, uuid)
        order.action_pos_order_paid()

        receipt = self.env['pos.receipt'].search(
            [('order_id', '=', order.id)], limit=1)
        self.assertEqual(
            receipt.sequence, order.greengate_receipt_id,
            "Kassakvittots nummer vinner — GreenGate ska rättas till samma "
            "nummer")
        seq.invalidate_recordset(['number_next'])
        self.assertEqual(
            receipt.sequence, int(seq.number_next) - 1,
            "Kassakvittot ska ha tagit seriens nästa nummer")

    @patch(POST_PATH, new=_fake_post)
    def test_config_counter_still_used_without_cash_register(self):
        """Scenario: modulen utan kassaregister (t.ex. lantteknik)."""
        session = self.env['pos.session'].create({'config_id': self.config.id})
        # On an install without pos_kassaregister_se there is no registration
        # unit at all; the session is opened first because the cash register
        # module gates session creation on a configured unit.
        self.config.registration_unit_id = False
        counter_before = self.config.greengate_receipt_id

        self.env['pos.order'].register_greengate_signature_from_ui(
            self._payload(session, 'uuid-counter-1'))

        log = self.env['greengate.api.log'].search(
            [('order_uuid', '=', 'uuid-counter-1')], limit=1)
        self.assertEqual(
            log.greengate_receipt_id, counter_before,
            "Utan kassaregister ska den egna räknaren användas som förut")
        self.config.invalidate_recordset(['greengate_receipt_id'])
        self.assertEqual(
            self.config.greengate_receipt_id, counter_before + 1,
            "Räknaren ska ha räknats upp som förut")
