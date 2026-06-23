from odoo import models, fields,api

class EventHotelBooking(models.Model):
    _inherit = 'event.registration'
    _description = 'Event Hotel Booking'

    hotel_id = fields.Many2one('event.hotel', string='Hotel Name',)
    room_number = fields.Char(string='Room Number')
    pickup_time = fields.Datetime(string='Pickup Time')
    type = fields.Selection([
        ('adult', 'Adult'),
        ('child', 'Child'),
        ('infant', 'Infant'),
    ], string='Type')

    size = fields.Char(string="Size")

    nationality_id = fields.Many2one(
        'res.country',
        string="Nationality"
    )

    vehicle_id = fields.Many2one(
        'fleet.vehicle',
        string="Vehicle"
    )
    adult = fields.Integer(string="Adult", default=0)
    child = fields.Integer(string="Child", default=0)
    infant = fields.Integer(string="Infant", default=0)
    driver_id = fields.Many2one(
        'res.partner',
        string="Driver",
        domain="[('category_id.name', '=', 'crew')]",
        store=True,
    )
    transfer = fields.Char(string="Transfer")

    remarks = fields.Text(string="Remarks")

    guide_ids = fields.Many2many(
        'res.partner',
        'registration_guide_rel',
        'guide_id',
        'partner_id',
        string="Guide",
        domain="[('category_id.name', '=', 'crew')]"
    )

    representative_ids = fields.Many2many(
        'res.partner',
        'registration_representative_rel',
        'registration_id',
        'partner_id',
        string="Representative",
        domain="[('category_id.name', '=', 'crew')]"
    )
    camera_man_ids = fields.Many2many(
        'res.partner',
        'registration_camera_man_rel',
        'registration_id',
        'partner_id',
        string="Camera Man",
        domain="[('category_id.name', '=', 'crew')]"
    )
    helper_ids = fields.Many2many(
        'res.partner',
        'registration_helper_rel',
        'registration_id',
        'partner_id',
        string="Helper",
        domain="[('category_id.name', '=', 'crew')]"
    )

    # @api.depends('vehicle_id')
    # def _compute_driver_id(self):
    #     for rec in self:
    #         rec.driver_id = rec.vehicle_id.driver_id if rec.vehicle_id else False


    def action_open_registration(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'event.registration',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.onchange('vehicle_id')
    def _onchange_vehicle_id(self):
        for rec in self:
            rec.driver_id = rec.vehicle_id.driver_id if rec.vehicle_id else False

    @api.onchange('driver_id')
    def _onchange_driver_id(self):
        for rec in self:
            if rec.vehicle_id and rec.driver_id:
                rec.vehicle_id.driver_id = rec.driver_id



    def action_print_hotel_booking_xlsx(self):
        return self.env.ref(
            'custom_events.action_event_registration_hotel_booking_xlsx'
        ).report_action(self,data={})
