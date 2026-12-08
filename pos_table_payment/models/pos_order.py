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
"""A paid but unregistered order is a documented interruption, not a loss.

SKVFS 2021:17 ch. 4 § 9 permits registration only when the control unit is
working and produces a control code. When capture succeeds but the code
cannot be fetched, the money is already taken — the payment must not be
silenced. The order enters ``payment_pending_registration`` and waits.

It is never registered later with a fabricated code. A made-up code is the
violation; a payment waiting for registration is a handleable interruption
(design D6).
"""
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class PosOrder(models.Model):
    """Order states for table payment."""

    _inherit = 'pos.order'

    table_payment_ids = fields.One2many(
        comodel_name='pos.table.payment',
        inverse_name='order_id',
        string='Table Payments',
    )
    table_payment_state = fields.Selection(
        selection=[
            ('none', 'No Table Payment'),
            ('pending_registration', 'Pending Registration'),
            ('registered', 'Registered'),
        ],
        string='Table Payment State',
        compute='_compute_table_payment_state',
        store=True,
        help="Pending Registration means the guest has paid but the sale is "
             "not yet in the cash register.",
    )
    table_payment_pending_since = fields.Datetime(
        string='Pending Since',
        compute='_compute_table_payment_state',
        store=True,
        help="Used to list orders that have waited too long for a control "
             "code.",
    )

    @api.depends('table_payment_ids.state', 'table_payment_ids.pending_since')
    def _compute_table_payment_state(self):
        for order in self:
            payments = order.table_payment_ids
            if not payments:
                order.table_payment_state = 'none'
                order.table_payment_pending_since = False
                continue
            pending = payments.filtered(
                lambda p: p.state == 'pending_registration')
            if pending:
                order.table_payment_state = 'pending_registration'
                order.table_payment_pending_since = min(
                    p.pending_since for p in pending if p.pending_since
                ) or False
                continue
            # Only a payment that reached the journal memory counts as
            # registered. A draft or captured payment is in flight.
            registered = payments.filtered(lambda p: p.state == 'registered')
            order.table_payment_state = (
                'registered' if registered else 'none')
            order.table_payment_pending_since = False

    def action_open_manual_queue(self):
        """Open the list of orders that need a manager's attention."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Manual Queue'),
            'res_model': 'pos.order',
            'view_mode': 'list,form',
            'domain': [('table_payment_state', '=', 'pending_registration')],
            'context': {'create': False},
        }

    def _register_table_payments(self, control_code_provider):
        """Register every captured payment on this order.

        ``control_code_provider`` is called with the payment and returns a
        control code, or ``None`` when the control unit is unreachable. A
        ``None`` leaves the payment pending — it is never replaced by a
        guessed code.
        """
        self.ensure_one()
        for payment in self.table_payment_ids.filtered(
                lambda p: p.state in ('captured', 'pending_registration')):
            code = control_code_provider(payment)
            if not code:
                payment.action_mark_pending()
                _logger.warning(
                    "Table payment %s on order %s is captured but has no "
                    "control code; waiting for registration.",
                    payment.name, self.name)
                continue
            payment.action_register(code)
        return True

    def write(self, vals):
        """A fabricated control code must not slip in through the order."""
        if any(key.endswith('control_code') for key in vals):
            raise UserError(_(
                "The control code is set on the payment by the control unit "
                "driver, not through the order."))
        return super().write(vals)
