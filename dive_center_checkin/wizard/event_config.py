
# -*- coding: utf-8 -*-


from odoo import fields, models,api
from odoo.exceptions import  ValidationError, UserError


class EventConfigurator(models.TransientModel):
    _inherit = "event.event.configurator"
    
    
    registration_time = fields.Datetime("Registration Time")
    exist_event_id = fields.Many2one("event.event", compute="_compute_exist_event")
    evailable_event_ids = fields.Many2many("event.event", compute="_compute_all_available")
    select_event_id = fields.Many2one("event.event", string="Select Event")
    generate_request = fields.Boolean("Generate Request")
    qty = fields.Float()
    raise_request = fields.Boolean("Raise Request")
    
    @api.constrains("raise_request","event_id")
    def _const_raise_req(self):
        if self.filtered(lambda x:x.raise_request and x.event_id):
            raise ValidationError("You cannot select an event and raise a request at the same time.")
    
    @api.depends("registration_time")
    def _compute_exist_event(self):
        for rec in self:
            if rec.evailable_event_ids:
                event_ticket = self.env["sale.order.line"]._get_available_event(rec.registration_time,rec.product_id,rec.qty)
                if event_ticket:
                    rec.exist_event_id = event_ticket[0].event_id
                else:
                    rec.exist_event_id = False
            else:
                rec.exist_event_id = False
                
                
    @api.depends("registration_time")
    def _compute_all_available(self):
            for rec in self:
                if rec.registration_time:
                    all_available = self.env["sale.order.line"]._get_available_event(rec.registration_time,rec.product_id,rec.qty,True)
                    
                    if all_available:
                        rec.evailable_event_ids = all_available.mapped("event_id")
                    else:
                        rec.evailable_event_ids = False
                    
                else:
                    
                    rec.evailable_event_ids = False
                    
            