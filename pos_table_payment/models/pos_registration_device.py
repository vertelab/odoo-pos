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
"""A device is either a terminal or a registration unit — never both.

A waiter's phone is a terminal. It sends payment attempts to a registration
unit, which is the cash register. Letting the phone be the cash register
would give a restaurant with five waiters five cash registers to declare
to Skatteverket, five journal memory series and five Z reports per day
(7 kap. 3 § SFL, 4 kap. 1 § SKVFS 2021:18).

The type is explicit. It is never derived from whether a unit happens to be
linked — an unlinked phone is a misconfiguration, not a cash register.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

DEVICE_TYPES = [
    ('terminal', 'Terminal'),
    ('registration_unit', 'Registration Unit'),
]


class PosRegistrationDevice(models.Model):
    """A device that takes or registers payment at the table."""

    _name = 'pos.registration.device'
    _description = 'Table Payment Device'
    _order = 'unit_id, name'

    name = fields.Char(
        string='Name',
        required=True,
        help="A name a human can recognise: 'Waiter 1 phone', 'Front desk'.",
    )
    device_type = fields.Selection(
        selection=DEVICE_TYPES,
        string='Device Type',
        required=True,
        default='terminal',
        help="A terminal sends payment attempts to a registration unit. "
             "A registration unit is the cash register itself.",
    )
    unit_id = fields.Many2one(
        comodel_name='pos.registration.unit',
        string='Registration Unit',
        ondelete='restrict',
        index=True,
        help="The cash register this device reports to. Required for a "
             "terminal; a registration unit is its own unit.",
    )
    hardware_id = fields.Char(
        string='Hardware ID',
        index=True,
        help="Stable identifier of the physical device, as reported by the "
             "client. Two devices may never share one.",
    )
    config_id = fields.Many2one(
        comodel_name='pos.config',
        string='POS Configuration',
        ondelete='restrict',
        index=True,
        help="The POS configuration this device is used in.",
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        compute='_compute_company_id',
        store=True,
        readonly=True,
    )
    active = fields.Boolean(string='Active', default=True)

    @api.depends('unit_id.company_id', 'config_id.company_id')
    def _compute_company_id(self):
        for device in self:
            device.company_id = (
                device.unit_id.company_id
                or device.config_id.company_id
                or self.env.company
            )

    @api.constrains('hardware_id')
    def _check_hardware_id_unique(self):
        """Two devices may not share a hardware id.

        The hardware id is how a client identifies itself. If two devices
        share one, the server cannot tell which phone took the payment —
        and the journal memory would attribute a sale to the wrong device.
        """
        for device in self.filtered('hardware_id'):
            # with_context(active_test=False): an archived device still holds
            # its hardware id, so a new device may not reuse it. Reusing it
            # would make old and new payments indistinguishable in the
            # journal memory.
            duplicate = self.with_context(active_test=False).search([
                ('id', '!=', device.id),
                ('hardware_id', '=', device.hardware_id),
            ], limit=1)
            if duplicate:
                raise ValidationError(_(
                    "The hardware id %(hw)s is already used by %(other)s. "
                    "Two devices cannot share one.",
                    hw=device.hardware_id,
                    other=duplicate.name,
                ))

    @api.constrains('device_type', 'unit_id')
    def _check_unit_required_for_terminal(self):
        """A terminal must report to a registration unit."""
        for device in self:
            if device.device_type == 'terminal' and not device.unit_id:
                raise ValidationError(_(
                    "The terminal %(name)s is not linked to a registration "
                    "unit. A terminal must report to a cash register.",
                    name=device.name,
                ))

    def _is_linked_to_registration_unit(self):
        """Return True when this device may take a payment.

        A registration unit is always usable. A terminal is usable only when
        it is linked to a unit — an unlinked phone must not open a session.
        """
        self.ensure_one()
        if self.device_type == 'registration_unit':
            return True
        return bool(self.unit_id)
