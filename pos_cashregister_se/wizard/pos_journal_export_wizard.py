# -*- coding: utf-8 -*-
##############################################################################
#
#    POS Kassaregister SE — Swedish cash register compliance
#    Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
##############################################################################
"""Wizard that produces the SKVFS 2021:16 export for download."""
import base64

from odoo import _, fields, models
from odoo.exceptions import UserError


class PosJournalExportWizard(models.TransientModel):
    _name = 'pos.journal.export.wizard'
    _description = 'Export journal memory per SKVFS 2021:16'

    unit_ids = fields.Many2many(
        'pos.registration.unit',
        string='Registration units',
        required=True,
        help="One or more registration units. Each entry carries the "
             "cash register designation it was registered under.",
    )
    date_from = fields.Date(string='From date', required=True)
    date_to = fields.Date(string='To date', required=True)
    file_data = fields.Binary(string='File', readonly=True)
    file_name = fields.Char(string='File name', readonly=True)
    state = fields.Selection(
        [('draft', 'Draft'), ('done', 'Done')],
        default='draft',
    )

    def action_export(self):
        """Build, validate and log the export, then offer the download."""
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError(_("The start date must be before the end date."))

        result = self.env['pos.journal.export'].export(
            self.unit_ids, self.date_from, self.date_to)

        self.write({
            'file_data': result['content'],
            'file_name': result['filename'],
            'state': 'done',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/?model=pos.journal.export.wizard'
                   '&id=%s&field=file_data&filename_field=file_name'
                   '&download=true' % self.id,
            'target': 'self',
        }
