import json
import logging
import time

from odoo import fields, models, api

from .greengate_api_log import vat_class_for

_logger = logging.getLogger(__name__)

BUSY_FAULT_CODES = {"5", "97"}
MAX_RETRIES_BUSY = 5
MAX_RETRIES_TIMEOUT = 2


class PosOrder(models.Model):
    _inherit = "pos.order"

    green_gate_signature = fields.Char(readonly=True)
    unit_id = fields.Char(readonly=True)
    first_print_date = fields.Datetime(string="First Print Date", readonly=True, copy=False)

    greengate_receipt_id = fields.Integer(
        string="GreenGate ReceiptId",
        readonly=True,
        copy=False,
        help="Unbroken ascending number series for this POS (1, 2, 3, ...).",
    )

    greengate_log_ids = fields.One2many(
        "greengate.api.log",
        "pos_order_id",
        string="GreenGate API Log",
        readonly=True,
    )

    green_gate_api_log_count = fields.Integer(
        string="GreenGate Log Count",
        compute="_compute_green_gate_api_log_count",
    )


    def _compute_green_gate_api_log_count(self):
        counts = self.env["greengate.api.log"].read_group(
            domain=[("pos_order_id", "in", self.ids)],
            fields=["pos_order_id"],
            groupby=["pos_order_id"],
        )
        count_map = {row["pos_order_id"][0]: row["pos_order_id_count"] for row in counts}
        for order in self:
            order.green_gate_api_log_count = count_map.get(order.id, 0)

    def action_pos_order_paid(self):
        res = super().action_pos_order_paid()
        for order in self:
            order._greengate_link_signature()
        return res

    def _greengate_link_signature(self):
        """Link the pre-validated signature to this order.

        The signature is requested from the frontend before validation and
        kept on the API log under the order's uuid. The link has to be made
        whether or not the frontend copied the signature into the order
        payload — the frontend does copy it, so the old
        ``if not self.green_gate_signature`` guard made this dead code and
        left every log row orphaned (no pos_order_id, no ReceiptId on the
        order).
        """
        self.ensure_one()
        if not self.config_id.use_greengate:
            return False
        if self._greengate_adopt_signature():
            return True
        if not self.green_gate_signature and not self.greengate_log_ids:
            self._greengate_register_receipt()
            return True
        return False

    @api.model
    def _greengate_vat_snapshot(self, order_vals):
        """VAT entries for an order that only exists in the frontend payload."""
        Tax = self.env['account.tax']
        by_class = {}
        for cmd in order_vals.get('lines') or []:
            if len(cmd) < 3 or not isinstance(cmd[2], dict):
                continue
            vals = cmd[2]
            subtotal = vals.get('price_subtotal') or 0.0
            tax_ids = vals.get('tax_ids') or []
            if tax_ids and isinstance(tax_ids[0], (list, tuple)):
                ids = []
                for tcmd in tax_ids:
                    if tcmd and tcmd[0] == 6:
                        ids = tcmd[2] or []
            else:
                ids = tax_ids
            for tax in Tax.browse(ids):
                vat_class = vat_class_for(tax.amount)
                entry = by_class.setdefault(vat_class, {
                    'class': vat_class,
                    'percentage': float(tax.amount),
                    'amount': 0.0,
                })
                entry['amount'] += subtotal * (tax.amount / 100.0)
        return [by_class[k] for k in sorted(by_class)]

    @api.model
    def register_greengate_signature_from_ui(self, order_vals):
        """Request a GreenGate signature before the order is validated.

        Nothing is saved. The order still lives only in the POS frontend, so the
        receipt is signed from the payload and the signature is kept on the API
        log, keyed by the order's uuid, for the validated order to adopt.

        Saving a draft here is what broke validation: the order, its lines and
        its payments were written to the database, and the frontend then sent
        the very same records again on validation (create commands carrying the
        same uuids), colliding on the unique uuid constraints.
        """
        session = self.env['pos.session'].sudo().browse(order_vals.get('session_id') or 0)
        cfg = session.config_id
        if not cfg or not cfg.use_greengate:
            return False
        order_uuid = order_vals.get('uuid')
        if not order_uuid:
            return False

        log = self.env['greengate.api.log'].sudo().search([
            ('order_uuid', '=', order_uuid),
            ('green_gate_signature', '!=', False),
        ], order='id desc', limit=1)

        if not log:
            receipt_id = self._greengate_preferred_receipt_id(cfg, session)
            log = self._greengate_send(
                cfg,
                {
                    'order_uuid': order_uuid,
                    'order_amount_total': order_vals.get('amount_total') or 0.0,
                    'order_amount_tax': order_vals.get('amount_tax') or 0.0,
                    'vat_snapshot': json.dumps(self._greengate_vat_snapshot(order_vals)),
                },
                receipt_id,
                first_is_new_session=True,
            )

        if log.green_gate_signature:
            return {
                'green_gate_signature': log.green_gate_signature,
                'unit_id': log.unit_id,
            }
        return False

    def _greengate_adopt_signature(self):
        """Link the pre-validated signature to this order and take it over.

        The signature was requested while the order was still only in the POS
        frontend, so the API log carries it under the order's uuid. Once the
        order exists, the log gets its pos_order_id and the order gets the
        signature — no second request to GreenGate for the same receipt.
        """
        self.ensure_one()
        if not self.uuid:
            return False
        log = self.env['greengate.api.log'].sudo().search([
            ('order_uuid', '=', self.uuid),
            ('green_gate_signature', '!=', False),
            ('pos_order_id', '=', False),
        ], order='id desc', limit=1)
        if not log:
            return False
        log.sudo().write({'pos_order_id': self.id})
        vals = {}
        if not self.green_gate_signature:
            vals['green_gate_signature'] = log.green_gate_signature
        if log.unit_id and not self.unit_id:
            vals['unit_id'] = log.unit_id
        if log.greengate_receipt_id and not self.greengate_receipt_id:
            vals['greengate_receipt_id'] = log.greengate_receipt_id
        if vals:
            self.sudo().write(vals)
        return True

    def action_view_green_gate_api_log(self):
        self.ensure_one()
        return {
            "name": "GreenGate API Logs",
            "type": "ir.actions.act_window",
            "res_model": "greengate.api.log",
            "view_mode": "list,form",
            "context": {"search_default_pos_order_id": self.id},
            "domain": [("pos_order_id", "=", self.id)],
        }

    @api.model
    def _greengate_preferred_receipt_id(self, cfg, session=None):
        """The ReceiptId to quote to GreenGate for a receipt about to be made.

        When a Swedish cash register module is installed it owns the receipt
        numbering (an unbroken series, 7 kap. 1 § SKVFS 2021:17) and GreenGate
        must be told *that* number: ReceiptId == kassakvitto number. The cash
        register fills in ``_kassaregister_peek_receipt_sequence``; it only
        reads the next number, nothing is consumed, so an abandoned draft
        cannot leave a gap in the legal series.

        Without the cash register hook (installs that use this module on its
        own) the config counter is used, as before.
        """
        peek = getattr(self, '_kassaregister_peek_receipt_sequence', None)
        if peek:
            number = peek(cfg, session)
            if number:
                return number
        return self._greengate_next_receipt_id(cfg)

    @api.model
    def _greengate_next_receipt_id(self, cfg):
        """Allocate a ReceiptId from the config counter.

        SELECT FOR UPDATE locks the config row so concurrent cashier sessions
        cannot take the same number.
        """
        self.env.cr.execute(
            "SELECT greengate_receipt_id FROM pos_config WHERE id = %s FOR UPDATE",
            (cfg.id,),
        )
        next_id = self.env.cr.fetchone()[0]
        self.env.cr.execute(
            "UPDATE pos_config SET greengate_receipt_id = %s WHERE id = %s",
            (next_id + 1, cfg.id),
        )
        cfg.invalidate_recordset(["greengate_receipt_id"])
        return next_id

    @api.model
    def _greengate_next_serial_no(self, cfg):
        """Allocate the next SerialNo. Each retry gets a fresh one (GreenGate spec)."""
        self.env.cr.execute(
            "SELECT greengate_serial_no FROM pos_config WHERE id = %s FOR UPDATE",
            (cfg.id,),
        )
        current = self.env.cr.fetchone()[0]
        self.env.cr.execute(
            "UPDATE pos_config SET greengate_serial_no = %s WHERE id = %s",
            (current + 1, cfg.id),
        )
        cfg.invalidate_recordset(["greengate_serial_no"])
        return current

    def _get_next_greengate_receipt_id(self):
        """Allocate a ReceiptId for this order, if not already set."""
        self.ensure_one()
        if self.greengate_receipt_id:
            return self.greengate_receipt_id
        next_id = self._greengate_preferred_receipt_id(
            self.config_id, self.session_id)
        self.greengate_receipt_id = next_id
        return next_id

    def _greengate_send(self, cfg, log_vals, receipt_id, first_is_new_session):
        """Send RegisterReceipt following the §8.6 retry rules; return the last log.

        - Timeout -> retry up to 2 times.
        - UNIT_BUSY (5) / SERVER_BUSY (97) -> wait 1s, retry up to 5 times.
        - Each retry gets a fresh SerialNo; ReceiptId stays the same.
        """
        timeout_attempts = 0
        busy_attempts = 0
        attempt = 0

        while True:
            serial_no = self._greengate_next_serial_no(cfg)
            log = self.env["greengate.api.log"].create(dict(
                log_vals,
                pos_config_id=cfg.id,
                receipt_type=cfg._get_greengate_receipt_type(),
                url=cfg._get_greengate_api_url(),
                greengate_is_new_session=1 if attempt == 0 and first_is_new_session else 0,
                greengate_receipt_id=receipt_id,
                greengate_serial_no=serial_no,
            ))
            log.greengate_register_receipt()

            # Success
            if log.status_code == "200" and log.response_type != "Fault":
                return log

            # UNIT_BUSY / SERVER_BUSY
            if log.status_code == "200" and log.fault_code in BUSY_FAULT_CODES:
                if busy_attempts < MAX_RETRIES_BUSY:
                    busy_attempts += 1
                    attempt += 1
                    time.sleep(1)
                    continue
                _logger.error("GreenGate: receipt %s hit BUSY limit.", receipt_id)
                return log

            # Timeout
            if log.status_code == "Timeout":
                if timeout_attempts < MAX_RETRIES_TIMEOUT:
                    timeout_attempts += 1
                    attempt += 1
                    continue
                _logger.error("GreenGate: receipt %s hit Timeout limit.", receipt_id)
                return log

            # Non-retryable
            _logger.error(
                "GreenGate: receipt %s non-retryable error — status %s, fault %s.",
                receipt_id, log.status_code, log.fault_code,
            )
            return log


    def _greengate_register_receipt(self):
        """Register this order with GreenGate (creates the signature unless it exists)."""
        self.ensure_one()

        if not self.config_id.use_greengate:
            return

        # A signature is normally requested from the frontend before validation.
        # Link it and take it over rather than asking GreenGate twice.
        if self._greengate_adopt_signature():
            return

        if self.green_gate_signature:
            _logger.info("Order %s already has a GreenGate signature, skipping.", self.id)
            return

        self._greengate_send(
            self.config_id,
            {"pos_order_id": self.id},
            self._get_next_greengate_receipt_id(),
            first_is_new_session=not self.greengate_log_ids,
        )

    def action_greengate_register_receipt(self):
        self.ensure_one()
        self._greengate_register_receipt()

    # ------------------------------------------------------------------
    # Receipt numbering shared with pos_kassaregister_se
    # ------------------------------------------------------------------
    def _kassaregister_receipt_sequence_taken(self, number):
        """Make GreenGate agree on the kassakvitto number the sale just took.

        Called from ``pos_kassaregister_se._kassaregister_take_receipt_sequence``
        through ``super()`` (this module sits later in the MRO, so an override
        of ``_kassaregister_take_receipt_sequence`` would be shadowed).

        The cash register owns the series (unbroken, 7 kap. 1 § SKVFS
        2021:17), so its number wins. GreenGate was quoted the number that was
        next when the order was signed; if the series has moved since (a
        parallel draft took it first, or the signed draft was abandoned) the
        sale must still carry a receipt whose ReceiptId matches its number.
        """
        self.ensure_one()
        if self.config_id.use_greengate:
            self._greengate_align_receipt_id(number)
        return number

    def _greengate_align_receipt_id(self, number):
        """Tell GreenGate which number the sale actually takes."""
        self.ensure_one()
        if self.greengate_receipt_id == number and self.green_gate_signature:
            return True
        log = self._greengate_send(
            self.config_id,
            {'pos_order_id': self.id},
            number,
            first_is_new_session=not self.greengate_log_ids,
        )
        vals = {'greengate_receipt_id': number}
        if log.green_gate_signature:
            vals['green_gate_signature'] = log.green_gate_signature
        if log.unit_id and not self.unit_id:
            vals['unit_id'] = log.unit_id
        self.sudo().write(vals)
        return True
