# -*- coding: utf-8 -*-
##############################################################################
#
#    POS Table Payment — payment at the table with Tap to Pay
#    Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
##############################################################################
"""Stripe Terminal — the payment channel.

This module answers one question: *did we get paid?* It does not answer
*whether the sale is registered by law* — that is the control unit's job
(see ``pos_table_payment_cashregister``). Keeping the two apart is the
whole point of design D1.

The transport is pluggable. ``_stripe_request`` is the single method that
speaks to Stripe; the default raises ``NotImplementedError`` until a
deployment configures a real account. Tests substitute a mock transport,
so the payment flow can be exercised without a Stripe account — but a mock
that has never been run against the real API is not evidence that the
integration works, and no task may be marked complete on that basis.

Secret key
----------
The secret key lives on the server, never in the client. The client asks
for a *connection token*, which is short-lived and scoped to a location.
A client that holds the secret key can charge any card the merchant can.
"""
import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

STRIPE_API_BASE = 'https://api.stripe.com'


class PosTablePaymentStripe(models.Model):
    """Stripe Terminal operations for table payments."""

    _inherit = 'pos.table.payment'

    stripe_connection_token = fields.Char(
        string='Stripe Connection Token',
        readonly=True,
        help="Short-lived token handed to the client. The client never sees "
             "the secret key.",
    )
    stripe_capture_method = fields.Selection(
        selection=[('automatic', 'Automatic'), ('manual', 'Manual')],
        string='Capture Method',
        default='manual',
        help="Manual capture lets the guest choose a tip after the card is "
             "read, before the money is taken (design D5).",
    )

    # ------------------------------------------------------------------
    # Transport — the one method a deployment overrides
    # ------------------------------------------------------------------
    @api.model
    def _stripe_request(self, method, path, payload=None):
        """Send a request to Stripe and return the parsed response.

        Override this in a deployment to speak to the real API. The base
        implementation refuses: a module that pretends to charge a card
        without a configured account is worse than one that says it cannot.
        """
        raise NotImplementedError(
            "No Stripe transport is configured. Set up a Stripe account with "
            "Terminal enabled for SE and override _stripe_request."
        )

    @api.model
    def _stripe_secret_configured(self):
        """Return True when a Stripe secret key is available on the server."""
        return bool(self.env['ir.config_parameter'].sudo().get_param(
            'pos_table_payment.stripe_secret_key'))

    # ------------------------------------------------------------------
    # 4.1 Connection token
    # ------------------------------------------------------------------
    @api.model
    def action_create_connection_token(self):
        """Fetch a Terminal connection token for the client.

        The client uses this instead of the secret key. The token is
        scoped and short-lived, so a stolen client cannot drain the account.
        """
        response = self._stripe_request(
            'POST', '/v1/terminal/connection_tokens')
        token = (response or {}).get('secret')
        if not token:
            raise UserError(_(
                "Stripe did not return a connection token. The client cannot "
                "connect to a reader without one."))
        return token

    # ------------------------------------------------------------------
    # 4.2 PaymentIntent
    # ------------------------------------------------------------------
    def action_create_payment_intent(self):
        """Create a PaymentIntent for the bill amount, manual capture."""
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_("A PaymentIntent is created once per payment."))
        if self.currency_id.name != 'SEK':
            raise UserError(_(
                "Table payment is implemented for SEK only. The order is in "
                "%(currency)s.", currency=self.currency_id.name))

        payload = {
            'amount': int(round(self.amount_bill * 100)),
            'currency': self.currency_id.name.lower(),
            'payment_method_types[]': 'card_present',
            'capture_method': self.stripe_capture_method,
        }
        response = self._stripe_request('POST', '/v1/payment_intents', payload)
        intent_id = (response or {}).get('id')
        if not intent_id:
            raise UserError(_(
                "Stripe did not return a PaymentIntent id."))
        self.write({'stripe_payment_intent_id': intent_id})
        return intent_id

    # ------------------------------------------------------------------
    # 4.3 Capture with the final amount
    # ------------------------------------------------------------------
    def action_capture_with_tip(self, amount_tip=0.0):
        """Capture bill plus tip, then record the captured state."""
        self.ensure_one()
        if not self.stripe_payment_intent_id:
            raise UserError(_(
                "There is no PaymentIntent to capture. Create one first."))
        if amount_tip < 0:
            raise UserError(_("A tip cannot be negative."))

        final_amount = self.amount_bill + amount_tip
        self._stripe_request(
            'POST',
            '/v1/payment_intents/%s/capture' % self.stripe_payment_intent_id,
            {'amount_to_capture': int(round(final_amount * 100))},
        )
        self.action_capture(amount_tip=amount_tip)
        return final_amount

    # ------------------------------------------------------------------
    # 4.6 Reconciliation id on pos.payment
    # ------------------------------------------------------------------
    def _link_payment_intent_to_pos_payment(self, pos_payment):
        """Store the intent id on the POS payment for reconciliation.

        Without this link a control finds Stripe reporting one amount and the
        cash register another, with no way to explain the difference
        (design D8).
        """
        self.ensure_one()
        if not self.stripe_payment_intent_id:
            raise UserError(_("No PaymentIntent to link."))
        pos_payment.write({
            'stripe_payment_intent_id': self.stripe_payment_intent_id,
        })
        return True
