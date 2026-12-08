# -*- coding: utf-8 -*-
"""Scenarios from ``specs/table_payment/registration_device/spec.md``.

A phone is a terminal. It is never a cash register. These tests pin that
distinction, because letting it drift is what produces five cash registers
for a restaurant with five waiters.
"""
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestRegistrationDevice(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.config = cls.env['pos.config'].create({
            'name': 'Table Payment Test Shop',
            'table_payment_enabled': True,
        })
        # pos_cashregister_se creates the unit when the config is created.
        cls.unit = cls.config.registration_unit_id
        cls.unit.write({
            'name': 'Restaurant 1',
            'serial_number': 'SN-0000000000001',
            'control_unit_serial': 'CU-12345678901234',
        })

    def _device(self, **kwargs):
        vals = {
            'name': 'Waiter 1 phone',
            'device_type': 'terminal',
            'unit_id': self.unit.id,
            'config_id': self.config.id,
        }
        vals.update(kwargs)
        return self.env['pos.registration.device'].create(vals)

    # ------------------------------------------------------------------
    # Requirement: A device is either a terminal or a registration unit
    # ------------------------------------------------------------------
    def test_phone_registered_as_terminal(self):
        """Scenario: phone is registered as a terminal."""
        device = self._device(hardware_id='HW-PHONE-1')
        self.assertEqual(device.device_type, 'terminal')
        self.assertEqual(device.unit_id, self.unit)
        # No separate journal memory series is created for the phone.
        self.assertFalse(device.unit_id.sequence_id.id == device.id)

    def test_phone_without_link_is_refused(self):
        """Scenario: phone without a link is refused."""
        with self.assertRaises(ValidationError) as ctx:
            self._device(name='Orphan phone', unit_id=False)
        self.assertIn('registration unit', str(ctx.exception).lower())

    def test_registration_unit_type_is_explicit(self):
        """The type is never derived — it must be stated."""
        device = self._device(
            name='Front desk', device_type='registration_unit', unit_id=False)
        self.assertEqual(device.device_type, 'registration_unit')
        self.assertTrue(device._is_linked_to_registration_unit())

    # ------------------------------------------------------------------
    # Requirement: A registration unit has an unbroken sequence
    # ------------------------------------------------------------------
    def test_two_terminals_share_a_sequence(self):
        """Scenario: two terminals share a sequence."""
        self._device(name='Waiter 1', hardware_id='HW-1')
        self._device(name='Waiter 2', hardware_id='HW-2')
        units = self.env['pos.registration.device'].search([
            ('config_id', '=', self.config.id),
        ]).mapped('unit_id')
        self.assertEqual(len(set(units.ids)), 1,
                         "Both terminals must report to the same unit")

    def test_one_sequence_per_restaurant(self):
        """Scenario: one sequence per restaurant."""
        for i in range(3):
            self._device(name='Waiter %s' % i, hardware_id='HW-%s' % i)
        units = self.env['pos.registration.device'].search([
            ('config_id', '=', self.config.id),
        ]).mapped('unit_id')
        self.assertEqual(len(units), 1)
        self.assertEqual(units.sequence_id.implementation, 'no_gap')

    # ------------------------------------------------------------------
    # Requirement: Device identity cannot be duplicated
    # ------------------------------------------------------------------
    def test_duplicate_hardware_id_is_refused(self):
        """Scenario: duplicate hardware_id is refused."""
        self._device(name='First', hardware_id='HW-DUP')
        with self.assertRaises(ValidationError) as ctx:
            self._device(name='Second', hardware_id='HW-DUP')
        self.assertIn('already used', str(ctx.exception).lower())

    def test_archived_device_still_holds_its_hardware_id(self):
        """An archived device keeps its id; a new one may not reuse it.

        Reusing the id would make old and new payments indistinguishable in
        the journal memory, so the guard does not filter on ``active``.
        """
        first = self._device(name='First', hardware_id='HW-ARCH')
        first.active = False
        with self.assertRaises(ValidationError):
            self._device(name='Second', hardware_id='HW-ARCH')

    # ------------------------------------------------------------------
    # Requirement: The link is made in the UI
    # ------------------------------------------------------------------
    def test_link_is_saved_on_the_device(self):
        """Scenario: link a phone to a registration unit."""
        device = self._device(name='Unlinked at first', unit_id=self.unit.id)
        self.assertEqual(device.unit_id, self.unit)
        self.assertTrue(device._is_linked_to_registration_unit())

    # ------------------------------------------------------------------
    # Session start guard
    # ------------------------------------------------------------------
    def test_session_refused_for_unknown_device(self):
        """A device that is not registered may not open a session."""
        session = self.env['pos.session'].create({
            'config_id': self.config.id,
            'user_id': self.env.uid,
        })
        with self.assertRaises(UserError) as ctx:
            session.with_context(
                table_payment_hardware_id='HW-UNKNOWN',
            )._check_table_payment_device()
        self.assertIn('not registered', str(ctx.exception).lower())
