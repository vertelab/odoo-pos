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
{
    'name': 'POS Cash Register SE',
    'version': '18.0.1.6.0',
    'category': 'Point of Sale',
    'summary': 'Swedish cash register per SKVFS 2021:17',
    'description': """
Swedish cash register compliance for Odoo Point of Sale.

Implements the requirements in Skatteverket's regulations:

* SKVFS 2021:17 — requirements on cash registers (technical compliance)
* SKVFS 2021:18 — use of cash registers
* SKVFS 2021:16 — standard export of the journal memory (XML)
* SFL ch. 39, BFL ch. 5 § 11 and ch. 42 § 2

Capabilities
------------
* **Journal memory** — append-only log of *all* cash register activity, not just
  sales. 32 event types, SHA-256 hash chain, PostgreSQL rules denying UPDATE
  and DELETE.
* **Registration unit** — cash register designation, model designation
  (must contain "SE"), serial number, unbroken per-unit sequence.
* **Z report** — daily closing report with its own sequence, grand total,
  VAT per rate, receipt count, drawer opening count, payment method split.
* **X report** — daily reconciliation that does *not* consume the Z
  sequence number.
* **XML export** — journal memory export per SKVFS 2021:16, validated against
  Skatteverket's XSD before delivery.
* **Receipt output** — receipt fields a–m including the point of sale address.
* **Training mode** — marks receipts "ÖVNING" (training), "KOPIA" (copy) and
  "EJ KVITTO" (not a receipt); the marking text itself is Swedish by law.
* **Guards** — blocks modification of completed sales, registration without
  receipt, more than one copy, and editing of pre-programmed article text.

Deadline
--------
Transitional provision 2 to SKVFS 2021:18 expires 2027-01-01. Cash registers
recording under the older wording of SKVFS 2021:17 ch. 4 § 10 may not be used
after that date. Control fee for deficiencies: SEK 12,500.

Manufacturer
------------
Vertel Sverige AB is the manufacturer per 8 kap. 1 § SKVFS 2021:17. A
manufacturer declaration and journal memory extract must reach Skatteverket no
later than two weeks before market release (8 kap. 4 §).
""",
    'author': 'Vertel Sverige AB',
    'website': 'https://vertel.se',
    'license': 'LGPL-3',
    'depends': [
        'point_of_sale',
        'l10n_se',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/pos_registration_unit_views.xml',
        'views/pos_journal_entry_views.xml',
        'views/pos_config_views.xml',
        'report/report_dagrapporter.xml',
        'report/receipt_cashregister.xml',
        'views/pos_report_views.xml',
        'wizard/pos_journal_export_wizard_views.xml',
        'views/menu.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_cashregister_se/static/src/**/*',
        ],
    },
    # The XSD files are needed at runtime for export validation.
    'include': [
        'schemas/xmls/**/*.xsd',
        'docs/*.md',
    ],
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
    'application': False,
    'installable': True,
}
