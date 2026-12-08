# -*- coding: utf-8 -*-
##############################################################################
#
#    POS Table Payment — Cash Register Bridge
#    Copyright (C) 2026 Vertel Sverige AB (<https://vertel.se>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
##############################################################################
"""The control code contract.

One method, two possible implementations:

* **Type A** — a physical control unit, reached over the CleanCash protocol
  (GreenGate Online is cloud-hosted CleanCash, so it is still Type A).
* **Type C** — a control system per SKVFS 2020:9, reached over an HTTP API
  that returns a signature.

Which one a deployment uses is configuration, not code (design D2). The
contract is deliberately the same for both, so the core never learns which
kind it is talking to.

The base implementation refuses. It does not derive a code locally: a
locally derived code is a fabricated code, and a fabricated code is the
violation SKVFS 2021:17 ch. 4 § 9 exists to prevent.
"""
import logging

from odoo import _, api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class PosTablePaymentControlCode(models.Model):
    """Fetch a control code for a captured table payment."""

    _inherit = 'pos.table.payment'

    # ------------------------------------------------------------------
    # 6.1 The contract
    # ------------------------------------------------------------------
    def _table_payment_control_code(self, receipt_dict):
        """Return a control code for the receipt, or None when unreachable.

        ``receipt_dict`` carries what the control unit needs to sign:
        amount, currency, timestamp, register designation, control unit
        serial. Return ``None`` — not an exception — when the unit cannot be
        reached, so the caller can hold the payment in
        ``pending_registration`` rather than fail the sale.

        Override this in the deployment's driver.
        """
        raise NotImplementedError(
            "No control unit driver is configured. Install a driver module "
            "for Type A (control unit) or Type C (control system) and "
            "override _table_payment_control_code."
        )

    # ------------------------------------------------------------------
    # Receipt data handed to the control unit
    # ------------------------------------------------------------------
    def _receipt_data_for_control_unit(self):
        """Build the dict the control unit signs."""
        self.ensure_one()
        unit = self.registration_unit_id
        if not unit:
            raise UserError(_(
                "The payment has no registration unit. A control code can "
                "only be issued for a registered cash register."))
        return {
            'amount': self.amount_captured,
            'currency': self.currency_id.name,
            'register_name': unit.name,
            'control_unit_serial': unit.control_unit_serial,
            'payment_intent_id': self.stripe_payment_intent_id,
            'occurred_at': self.create_date,
        }

    # ------------------------------------------------------------------
    # Reachability — asked before the card is read (D6)
    # ------------------------------------------------------------------
    def _control_unit_reachable(self):
        """Return True when the control unit answers.

        The client asks this *before* showing the card screen, so the waiter
        can abort instead of taking money that cannot be registered. The base
        implementation assumes reachable; a driver overrides it with a real
        ping.
        """
        return True

    # ------------------------------------------------------------------
    # 6.4 / 6.5 Registration with a code, never without
    # ------------------------------------------------------------------
    def action_register_with_control_unit(self):
        """Ask the control unit for a code and register if one comes back.

        Returns True when registered, False when the payment was left
        pending. It never raises on an unreachable unit — the money is
        already taken, and failing here would hide that.
        """
        self.ensure_one()
        if self.state not in ('captured', 'pending_registration'):
            raise UserError(_(
                "Only a captured payment can be registered."))

        try:
            code = self._table_payment_control_code(
                self._receipt_data_for_control_unit())
        except NotImplementedError:
            raise
        except Exception as exc:  # transport failure
            _logger.warning(
                "Control unit unreachable for table payment %s: %s",
                self.name, exc)
            code = None

        if not code:
            self.action_mark_pending()
            return False

        self.action_register(code)
        return True

    # ------------------------------------------------------------------
    # 6.5 The code also lands on the receipt
    # ------------------------------------------------------------------
    def _journal_payload(self):
        """The payload written to the journal memory for this payment."""
        self.ensure_one()
        return {
            'channel': 'table_payment',
            'control_code': self.control_code,
            'stripe_payment_intent_id': self.stripe_payment_intent_id,
            'amount_bill': self.amount_bill,
            'amount_tip': self.amount_tip,
            'amount_captured': self.amount_captured,
            'payment_method': self.payment_method,
        }


class PosReportZ(models.Model):
    """Fill the tip figure in the Z-dagrapport.

    ``pos_cashregister_se`` computes the Z-report and leaves ``tip_total`` at
    zero because it does not know about table payments. The tip lives on
    ``pos.table.payment``, so the bridge is the module that can fill it.

    The Z template already carries a "Dricks" row that reads ``tip_total``
    (``pos_cashregister_se/report/report_dagrapporter.xml``), so the figure
    appears as its own line without a new line type — a tip is neither a
    payment method, a VAT rate nor a product group, and inventing a line
    type that no template renders would be dead weight.
    """

    _inherit = 'pos.report.z'

    @api.model
    def _collect_figures(self, session, unit, sales_date):
        """Add the tip total to the Z-report figures."""
        data = super()._collect_figures(session, unit, sales_date)
        data['tip_total'] = self._table_payment_tip_total(session)
        return data

    @api.model
    def _table_payment_tip_total(self, session):
        """Sum the tips registered in this session.

        Only a payment that reached the journal memory counts. A tip on a
        payment still waiting for its control code is not yet a registered
        sale; reporting it would put an amount in the register that the
        journal memory does not hold (SKVFS 2021:17 ch. 4 § 9).
        """
        payments = self.env['pos.table.payment'].search([
            ('order_id.session_id', '=', session.id),
            ('state', '=', 'registered'),
        ])
        return sum(payments.mapped('amount_tip'))
