# -*- coding: utf-8 -*-
##############################################################################
#
#    POS Table Payment — pay at the table with Tap to Pay
#    Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Lesser General Public License for more details.
#
#    You should have received a copy of the GNU Lesser General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
{
    'name': 'POS Table Payment',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Payment at the table with Tap to Pay, tips and control code',
    'description': """
Payment at the table.

A waiter takes payment at the table with their own phone. The phone is a
*terminal*, never a cash register: registration happens in one registration
unit per restaurant, so that a restaurant with five waiters does not end up
with five cash registers to declare.

Two layers, never one:

* **Stripe Terminal** — answers "did we get paid?"  Card acquiring, SCA,
  Tap to Pay on iPhone/Android.
* **Control unit / control system** — answers "is the sale registered by
  law?"  Control code per SKVFS 2021:17 ch. 4 § 9.

A Stripe ``PaymentIntent`` with ``status: succeeded`` is a payment, not a
cash register registration. The receipt must carry a control code, and
Stripe does not provide one.

Capabilities
------------
* **Card payment** — Tap to Pay against the table's ``pos.order``.
* **Tips** — chosen after the card is read, captured with the final amount,
  booked VAT-free on its own line.
* **Registration device** — explicit ``terminal`` / ``registration_unit``,
  so a phone cannot silently become its own cash register.
* **Control code** — no registration in the journal memory without a code.
* **Offline and interruption** — a paid but unregistered order waits in
  ``payment_pending_registration``; it is never registered with a made-up code.
* **Receipt** — payment method, control code and tip, printed and digital.

Depends on ``pos_cashregister_se`` only through the optional bridge module
``pos_table_payment_cashregister``. This module alone takes payments; it
does not claim to satisfy the cash register regulation.
""",
    'author': 'Vertel Sverige AB',
    'website': 'https://vertel.se',
    'license': 'LGPL-3',
    'depends': [
        'point_of_sale',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/pos_registration_device_views.xml',
        'views/pos_table_payment_views.xml',
        'views/pos_config_views.xml',
        'views/menu.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_table_payment/static/src/**/*',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
