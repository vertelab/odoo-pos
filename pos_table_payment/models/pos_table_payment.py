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
"""A payment attempt at a table.

One record per attempt, whether it succeeds or not. The record is the
bridge between the Stripe ``PaymentIntent`` and the ``pos.order``: it holds
the intent id used for reconciliation, the tip chosen after the card was
read, and the control code once the control unit has signed.

The sequence in design D4 is enforced here:

1. ``draft``            — intent created, card not yet read
2. ``card_read``        — card read, tip may be chosen
3. ``captured``         — money taken; registration may follow
4. ``registered``       — control code obtained, journal memory written
5. ``pending_registration`` — captured but no control code (D6)
6. ``failed``           — declined or aborted; no money taken
"""
from odoo import _, api, fields, models
from odoo.exceptions import UserError

PAYMENT_STATES = [
    ('draft', 'Draft'),
    ('card_read', 'Card Read'),
    ('captured', 'Captured'),
    ('registered', 'Registered'),
    ('pending_registration', 'Pending Registration'),
    ('failed', 'Failed'),
]

PAYMENT_METHODS = [
    ('tap_to_pay', 'Tap to Pay'),
    ('cash', 'Kontant'),
    ('other', 'Other'),
]


class PosTablePayment(models.Model):
    """One payment attempt at a table."""

    _name = 'pos.table.payment'
    _description = 'Table Payment Attempt'
    _order = 'create_date desc, id desc'

    name = fields.Char(
        string='Reference',
        compute='_compute_name',
        store=True,
    )
    order_id = fields.Many2one(
        comodel_name='pos.order',
        string='POS Order',
        required=True,
        ondelete='restrict',
        index=True,
    )
    device_id = fields.Many2one(
        comodel_name='pos.registration.device',
        string='Device',
        ondelete='restrict',
        index=True,
        help="The terminal that took the payment.",
    )
    registration_unit_id = fields.Many2one(
        comodel_name='pos.registration.unit',
        string='Registration Unit',
        compute='_compute_registration_unit_id',
        store=True,
        readonly=True,
        help="The cash register the payment is registered against. Taken "
             "from the device, so a terminal always reports to its unit.",
    )
    state = fields.Selection(
        selection=PAYMENT_STATES,
        string='State',
        default='draft',
        required=True,
        readonly=True,
        index=True,
    )
    payment_method = fields.Selection(
        selection=PAYMENT_METHODS,
        string='Payment Method',
        default='tap_to_pay',
        required=True,
        help="Stated on the receipt per 7 kap. 1 § SKVFS 2021:17.",
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        related='order_id.currency_id',
        store=True,
        readonly=True,
    )
    amount_bill = fields.Monetary(
        string='Bill Amount',
        currency_field='currency_id',
        help="The amount before any tip.",
    )
    amount_tip = fields.Monetary(
        string='Tip',
        currency_field='currency_id',
        default=0.0,
        help="Chosen after the card is read. VAT-free, booked on its own line.",
    )
    amount_captured = fields.Monetary(
        string='Captured Amount',
        currency_field='currency_id',
        compute='_compute_amount_captured',
        store=True,
        help="Bill plus tip — the amount actually captured.",
    )
    stripe_payment_intent_id = fields.Char(
        string='Stripe PaymentIntent',
        index=True,
        readonly=True,
        help="Reconciliation against the Stripe dashboard. A payment without "
             "this id cannot be matched to a card transaction.",
    )
    control_code = fields.Char(
        string='Control Code',
        readonly=True,
        help="Code returned by the control unit or control system. Required "
             "before the payment may be registered (SKVFS 2021:17 ch. 4 § 9).",
    )
    pending_since = fields.Datetime(
        string='Pending Since',
        readonly=True,
        help="When the payment entered payment_pending_registration.",
    )
    retry_count = fields.Integer(
        string='Retry Count',
        default=0,
        readonly=True,
        help="Number of attempts to fetch the control code.",
    )
    company_id = fields.Many2one(
        related='order_id.company_id',
        store=True,
        readonly=True,
    )

    @api.depends('order_id.name', 'create_date')
    def _compute_name(self):
        for payment in self:
            payment.name = '%s / %s' % (
                payment.order_id.name or _('Order'),
                payment.create_date or '',
            )

    @api.depends('device_id.unit_id')
    def _compute_registration_unit_id(self):
        for payment in self:
            payment.registration_unit_id = payment.device_id.unit_id

    @api.depends('amount_bill', 'amount_tip')
    def _compute_amount_captured(self):
        for payment in self:
            payment.amount_captured = payment.amount_bill + payment.amount_tip

    # ------------------------------------------------------------------
    # Guards
    # ------------------------------------------------------------------
    def write(self, vals):
        """The control code is written once, by the driver, and never by hand.

        A fabricated control code is the violation the cash register
        regulation exists to prevent (SKVFS 2021:17 ch. 4 § 9). Allowing it
        through ``write`` would make the guard in ``_register`` pointless.
        """
        if 'control_code' in vals:
            for payment in self:
                if not self.env.context.get('table_payment_control_unit'):
                    raise UserError(_(
                        "The control code cannot be set manually. It is "
                        "returned by the control unit or control system "
                        "(SKVFS 2021:17 ch. 4 § 9)."
                    ))
                if payment.control_code:
                    raise UserError(_(
                        "The control code is already set on %(name)s and "
                        "cannot be replaced.",
                        name=payment.name,
                    ))
        return super().write(vals)

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------
    def action_card_read(self):
        """Card read, tip may now be chosen."""
        for payment in self:
            if payment.state != 'draft':
                raise UserError(_(
                    "A card can only be read on a draft payment."))
            payment.state = 'card_read'

    def action_capture(self, amount_tip=None):
        """Capture the bill plus the chosen tip."""
        for payment in self:
            if payment.state not in ('draft', 'card_read'):
                raise UserError(_(
                    "Only a payment that has not been captured can be "
                    "captured."))
            vals = {'state': 'captured'}
            if amount_tip is not None:
                vals['amount_tip'] = amount_tip
            payment.write(vals)

    def action_fail(self):
        """The card was declined or the guest aborted. No money was taken."""
        for payment in self:
            payment.state = 'failed'

    def action_register(self, control_code):
        """Register the payment in the journal memory.

        Refuses without a control code: 4 kap. 9 § SKVFS 2021:17 permits
        registration only when the control unit is working and produces a
        code. A payment that cannot be registered stays in
        ``pending_registration`` instead.
        """
        for payment in self:
            if not control_code:
                raise UserError(_(
                    "A payment cannot be registered without a control code "
                    "(SKVFS 2021:17 ch. 4 § 9)."))
            if payment.state not in ('captured', 'pending_registration'):
                raise UserError(_(
                    "Only a captured payment can be registered."))
            payment.with_context(table_payment_control_unit=True).write({
                'control_code': control_code,
                'state': 'registered',
                'pending_since': False,
            })
        return True

    def action_mark_pending(self):
        """Money taken, no control code. The payment waits — it is not lost."""
        for payment in self:
            payment.write({
                'state': 'pending_registration',
                'pending_since': fields.Datetime.now(),
            })

    def action_retry_registration(self):
        """Try to fetch the control code again for a pending payment."""
        for payment in self.filtered(
                lambda p: p.state == 'pending_registration'):
            payment.retry_count += 1
        return True
