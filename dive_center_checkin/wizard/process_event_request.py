
# -*- coding: utf-8 -*-


from odoo import fields, models,api
from odoo.exceptions import ValidationError

class ProcessEventRequest(models.TransientModel):
    _name = "process.event.request"
    
    processing_type = fields.Selection([('add_to_existing','Add to Existing Event'),('create_new_one','Create New Event')],
                                        string="Processing Type", required=True)
    
    
    event_id = fields.Many2one("event.event", "Use Existing Event")
    event_time = fields.Datetime("Event Time")
    
    product_id = fields.Many2one("product.product")
    total_qty = fields.Float("Qty")
    order_line_ids = fields.Many2many("sale.order.line")
    request_ids = fields.Many2many("event.request")
    
    event_name = fields.Char("Event Name")
    event_template_id = fields.Many2one("event.type")
    date_begin = fields.Datetime("Begin Date")
    date_end = fields.Datetime("End Date")
    
    def action_process_requests(self):
        event_ticket , event = False , False
        if self.processing_type == "add_to_existing":
            if self.total_qty > self.event_id.seats_available:
               raise ValidationError("Not enough available seats in the %s event."%(self.event_id.name))
           
            event = self.event_id
            event_ticket = self.event_id.event_ticket_ids.filtered(lambda x:x.product_id == self.product_id)
           
            
        elif self.processing_type == "create_new_one":
            event = self.env["event.event"].create({"event_type_id":self.event_template_id.id,
                                            "name":self.event_name,
                                            "date_begin":self.date_begin,
                                            "date_end":self.date_end
                                            })
            
            event_ticket = event.event_ticket_ids.filtered(lambda x:x.product_id == self.product_id)
        
        
        if event_ticket and event:
            self.order_line_ids.write({'event_id':event.id,'event_ticket_id':event_ticket})
            self.order_line_ids._init_registrations()
            self.request_ids.write({'event_id':event.id,'event_ticket_id':event_ticket.id})
            self.request_ids.write({"state":"event_created"})
            
            
        