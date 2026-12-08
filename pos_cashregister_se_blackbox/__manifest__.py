# -*- coding: utf-8 -*-
{
    'name': 'POS Cash Register SE — Control Unit Bridge',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Connects the cash register to a control unit or control system',
    'description': """
Control unit bridge for the Swedish cash register.

Cash register law requires every receipt to be signed by a control unit
or a control system before it is produced. This module is the driver: it
takes receipt data from the core module, sends it to the control unit and
writes the control code back.

Without this module (or another driver) the cash register refuses to
produce receipts — it never guesses a control code.
""",
    'author': 'Vertel Sverige AB',
    'website': 'https://vertel.se',
    'license': 'LGPL-3',
    'depends': ['pos_cashregister_se'],
    'data': [],
    'installable': True,
    'application': False,
    'auto_install': False,
}
