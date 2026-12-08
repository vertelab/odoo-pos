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
from odoo import fields, models


class PosPayment(models.Model):
    """Carry the Stripe intent id so a payment can be reconciled."""

    _inherit = 'pos.payment'

    stripe_payment_intent_id = fields.Char(
        string='Stripe PaymentIntent',
        index=True,
        copy=False,
        help="Links this payment to the card transaction in the Stripe "
             "dashboard. Without it, a control finds two amounts and no "
             "explanation.",
    )
    table_payment_id = fields.Many2one(
        comodel_name='pos.table.payment',
        string='Table Payment',
        ondelete='set null',
        index=True,
    )
