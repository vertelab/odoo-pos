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
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Lesser General Public License for more details.
#
#    You should have received a copy of the GNU Lesser General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
"""The program version of this module, in one place.

4 kap. 3 § SKVFS 2021:17 requires the program version to be a unique
designation that changes on every change to the program. The module's own
manifest is the only true source for that designation — a version number
written into a template or a fallback string drifts the moment the module
is bumped.
"""
import logging

_logger = logging.getLogger(__name__)

MODULE_NAME = 'pos_kassaregister_se'


def module_version(env):
    """Return the installed version of this module.

    Reads the installed module record first (what is actually running in
    this database) and falls back to the manifest on disk, which is the
    only remaining source if the module is not yet registered.
    """
    module = env['ir.module.module'].search(
        [('name', '=', MODULE_NAME)], limit=1)
    if module and module.latest_version:
        return module.latest_version
    try:
        from odoo.modules.module import get_manifest
        version = get_manifest(MODULE_NAME).get('version')
    except Exception:  # pragma: no cover — manifest missing is not a state
        _logger.warning("Could not read the manifest of %s", MODULE_NAME)
        version = False
    return version or ''
