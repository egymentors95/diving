# -*- coding: utf-8 -*-
from odoo import models, fields,api

class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'
    driver_id = fields.Many2one(
        'res.partner',
        string="Driver",
        domain="[('category_id.name', '=', 'crew')]",
        store=True,
        readonly=True
    )

class EventVechile(models.Model):
    _inherit = 'fleet.vehicle.assignation.log'

    registration_event_id = fields.Many2one('event.registration',string="Registration Event")
    driver_id = fields.Many2one(
        'res.partner',
        string="Driver",
        domain="[('category_id.name', '=', 'crew')]",
        store=True
    )



