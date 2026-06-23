from odoo import models, fields, api

class EventHotel(models.Model):
    _name = 'event.hotel'
    _description = 'Event Hotel'

    name = fields.Char(string="Hotel Name", required=True)
    address = fields.Char(string="Address")
    phone = fields.Char(string="Phone")
    email = fields.Char(string="Email")
    website = fields.Char(string="Website")
    capacity = fields.Integer(string="Capacity")
    active = fields.Boolean(string="Active", default=True)