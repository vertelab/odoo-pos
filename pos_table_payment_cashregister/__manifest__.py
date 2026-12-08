# -*- coding: utf-8 -*-
{
    'name': 'POS Table Payment — Cash Register Bridge',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Requires a control code before a table payment is registered',
    'description': """
Cash register bridge for payment at the table.

Connects ``pos_table_payment`` to ``pos_cashregister_se``: every completed
table payment must carry a control code from a control unit or control
system before it may be written to the journal memory (SKVFS 2021:17
ch. 4 § 9).

Without this module the table payment module takes payments but does not
register them in a cash register. With it, a payment that cannot be
registered is held in ``payment_pending_registration`` — it is never
registered with a fabricated code.

The control unit transport is pluggable. ``_table_payment_control_code``
is the single method a deployment overrides to speak to its actual unit
or system; the default refuses, because guessing a control code is the
violation the regulation exists to prevent.
""",
    'author': 'Vertel Sverige AB',
    'website': 'https://vertel.se',
    'license': 'LGPL-3',
    'depends': [
        'pos_table_payment',
        'pos_cashregister_se',
    ],
    'data': [],
    'installable': True,
    'application': False,
    'auto_install': False,
}
