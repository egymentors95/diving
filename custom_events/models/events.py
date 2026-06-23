from odoo import models, fields, api

class EventEvent(models.Model):
    _inherit = "event.event"

    # كل الـ crew fields computed & readonly
    guide_ids = fields.Many2many(
        'res.partner',
        compute="_compute_crew_data",
        string="Guide",
        readonly=True,
        domain="[('category_id.name', '=', 'crew')]"
    )
    representative_ids = fields.Many2many(
        'res.partner',
        compute="_compute_crew_data",
        string="Representative",
        readonly=True,
        domain="[('category_id.name', '=', 'crew')]"
    )
    camera_man_ids = fields.Many2many(
        'res.partner',
        compute="_compute_crew_data",
        string="Camera Man",
        readonly=True,
        domain="[('category_id.name', '=', 'crew')]"
    )
    helper_ids = fields.Many2many(
        'res.partner',
        compute="_compute_crew_data",
        string="Helper",
        readonly=True,
        domain="[('category_id.name', '=', 'crew')]"
    )

    vehicle_ids = fields.Many2many(
        'fleet.vehicle',
        compute="_compute_transport_data",
        string="Vehicles",
        readonly=True
    )

    driver_ids = fields.Many2many(
        'res.partner',
        compute="_compute_transport_data",
        string="Drivers",
        readonly=True
    )

    vehicle_count = fields.Integer(
        compute="_compute_event_transport",
        string="Vehicles Count"
    )

    @api.depends('registration_ids.guide_ids',
                 'registration_ids.representative_ids',
                 'registration_ids.camera_man_ids',
                 'registration_ids.helper_ids')
    def _compute_crew_data(self):
        for event in self:
            # جمع كل الـ crew من كل التسجيلات
            event.guide_ids = event.registration_ids.mapped('guide_ids')
            event.representative_ids = event.registration_ids.mapped('representative_ids')
            event.camera_man_ids = event.registration_ids.mapped('camera_man_ids')
            event.helper_ids = event.registration_ids.mapped('helper_ids')

    @api.depends('registration_ids.vehicle_id', 'registration_ids.vehicle_id.driver_id')
    def _compute_event_transport(self):
        for event in self:
            vehicles = event.registration_ids.mapped('vehicle_id')
            event.vehicle_ids = vehicles
            event.vehicle_count = len(vehicles)
            event.driver_ids = vehicles.mapped('driver_id')

    @api.depends('registration_ids.vehicle_id')
    def _compute_transport_data(self):
        for event in self:
            vehicles = event.registration_ids.mapped('vehicle_id')
            drivers = vehicles.mapped('driver_id')

            event.vehicle_ids = vehicles
            event.driver_ids = drivers

    def action_open_event_vehicles(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Event Vehicles',
            'res_model': 'fleet.vehicle',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.vehicle_ids.ids)],
            'context': {'create': False},
        }

    def action_print_hotel_transfer_xlsx(self):
        self.ensure_one()

        return self.env.ref(
            'custom_events.action_event_hotel_booking_xlsx'
        ).report_action(self, data={})

