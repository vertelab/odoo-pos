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
"""A tip is not payment for a good or a service.

Tips are not VAT-liable. Putting a tip on the food line would make the VAT
wrong and the Z report's VAT fields wrong (design D5). The tip therefore
gets its own order line, with a dedicated VAT-free product, so it can be
reported separately and reconciled on its own account.
"""
from odoo import _, api, fields, models
from odoo.exceptions import UserError

TIP_PRESETS = [
    ('none', 'No Tip'),
    ('10', '10 %'),
    ('15', '15 %'),
    ('20', '20 %'),
    ('custom', 'Custom Amount'),
]


class PosTipLine(models.Model):
    """A tip line on a table payment."""

    _name = 'pos.tip.line'
    _description = 'Table Payment Tip Line'
    _order = 'payment_id, id'

    payment_id = fields.Many2one(
        comodel_name='pos.table.payment',
        string='Payment',
        required=True,
        ondelete='cascade',
        index=True,
    )
    order_id = fields.Many2one(
        related='payment_id.order_id',
        store=True,
        readonly=True,
        index=True,
    )
    preset = fields.Selection(
        selection=TIP_PRESETS,
        string='Tip Preset',
        default='none',
        required=True,
        help="The tip was chosen after the card was read, before capture.",
    )
    percentage = fields.Float(
        string='Percentage',
        digits=(5, 2),
        help="Set for the 10/15/20 presets; 0 for a custom amount.",
    )
    amount = fields.Monetary(
        string='Tip Amount',
        currency_field='currency_id',
        required=True,
    )
    currency_id = fields.Many2one(
        related='payment_id.currency_id',
        store=True,
        readonly=True,
    )
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Tip Product',
        ondelete='restrict',
        help="A dedicated VAT-free product with its own income account, so "
             "that tips can be reconciled apart from sales.",
    )

    @api.constrains('product_id')
    def _check_tip_product_is_vat_free(self):
        """A tip product must carry a 0 % VAT rate.

        Booking a tip on a VAT-liable product would put VAT on an amount
        that is not consideration for a supply.
        """
        for line in self.filtered('product_id'):
            if line.product_id.taxes_id:
                raise UserError(_(
                    "The tip product %(product)s carries VAT. A tip is not "
                    "consideration for a good or a service and must be "
                    "VAT-free.",
                    product=line.product_id.display_name,
                ))

    @api.model
    def _amount_for_preset(self, preset, bill_amount):
        """Return the tip amount for a preset and a bill amount."""
        percentages = {'10': 10.0, '15': 15.0, '20': 20.0}
        if preset in percentages:
            return bill_amount * percentages[preset] / 100.0
        return 0.0
