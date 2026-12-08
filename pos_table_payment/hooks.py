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
"""A VAT-free product for tips, one per company.

A tip is not consideration for a good or a service. Booking it on a
VAT-liable product would put VAT on an amount that carries none (design D5).
The product is created on install and on company creation.
"""
import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

TIP_PRODUCT_XMLID = 'pos_table_payment.product_product_tip'


def _ensure_tip_product(env, company):
    """Create the VAT-free tip product for a company if it is missing."""
    Product = env['product.product'].sudo().with_company(company)
    existing = Product.search([
        ('name', '=', 'Tips'),
        ('company_id', 'in', [company.id, False]),
    ], limit=1)
    if existing:
        return existing

    product = Product.create({
        'name': 'Tips',
        'type': 'service',
        'sale_ok': True,
        'purchase_ok': False,
        'taxes_id': [(5, 0, 0)],
        'company_id': company.id,
        'description_sale': 'Tip, VAT-free',
    })
    _logger.info("Created VAT-free tip product for %s", company.name)
    return product


def post_init_hook(env_or_cr, registry=None):
    """Create the tip product for every existing company."""
    if registry is None:
        env = env_or_cr
    else:  # Odoo < 17 signature
        env = api.Environment(env_or_cr, SUPERUSER_ID, {})
    for company in env['res.company'].sudo().search([]):
        _ensure_tip_product(env, company)
