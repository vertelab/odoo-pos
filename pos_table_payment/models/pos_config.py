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


class PosConfig(models.Model):
    """Turn table payment on per POS configuration."""

    _inherit = 'pos.config'

    table_payment_enabled = fields.Boolean(
        string='Table Payment',
        default=False,
        help="Let waiters take payment at the table with their own phone. "
             "The phone is a terminal, never a cash register.",
    )
    table_payment_brand_color = fields.Char(
        string='Tap to Pay Brand Colour',
        default='#1a1a1a',
        help="Colour of the Tap to Pay screen. Hex, e.g. #1a1a1a.",
    )
