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
"""Session start is refused when the device is not linked to a unit.

An unlinked phone would otherwise take payments that cannot be attributed
to any cash register. Refusing at session start is earlier and clearer than
refusing at the first payment.
"""
from odoo import _, models
from odoo.exceptions import UserError


class PosSession(models.Model):
    """Refuse a session on a device that is not linked to a unit."""

    _inherit = 'pos.session'

    def _check_table_payment_device(self):
        """Raise when the current device may not take table payments."""
        device = self.env['pos.registration.device']
        hardware_id = self.env.context.get('table_payment_hardware_id')
        if not hardware_id:
            return True
        device = device.search([('hardware_id', '=', hardware_id)], limit=1)
        if not device:
            raise UserError(_(
                "This device is not registered. A terminal must be linked to "
                "a registration unit before it can take payment."))
        if not device._is_linked_to_registration_unit():
            raise UserError(_(
                "The device %(name)s is not linked to a registration unit. "
                "Link it before opening a session.",
                name=device.name))
        return True

    def action_pos_session_open(self, *args, **kwargs):
        self._check_table_payment_device()
        return super().action_pos_session_open(*args, **kwargs)
