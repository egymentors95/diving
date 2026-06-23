# -*- coding: utf-8 -*-


from odoo import fields, models, api
from odoo.exceptions import ValidationError
class ER(models.Model):
    _name = "event.request"
    _description = "Event Request"
    _order = "id desc"
            
    
    name = fields.Char(compute="_compute_name", store=True, readonly=True)
    
    sol_id = fields.Many2one("sale.order.line", required=True)
    qty = fields.Float("Quantity", related="sol_id.product_uom_qty", store=True,)
    order_id = fields.Many2one("sale.order", related="sol_id.order_id", string="Order",store=True, readonly=True)
    customer_id = fields.Many2one("res.partner", related="sol_id.order_id.partner_id", string="Customer",store=True, readonly=True)
    registration_time = fields.Datetime("Registration Time", related="sol_id.registration_time", store=True, readonly=True)
    product_id = fields.Many2one("product.product", "Product", related="sol_id.product_id", store=True, readonly=True)
    event_id = fields.Many2one("event.event", string="Event", readonly=True)
    event_ticket_id = fields.Many2one("event.event.ticket", string="Ticket", readonly=True)
    state = fields.Selection([('draft','Draft'),('event_created','Event Created')], readonly=True)
    
    @api.model_create_multi
    def create(self,vals):
        for val in vals:
            val["name"] = self.env['ir.sequence'].next_by_code('event.request')
        
        return super().create(val)
        
    
    def _process_event_reqs(self):
        if len(set(self.mapped("product_id"))) != 1:
            raise ValidationError("You should select requests with the same product.")
        if self.filtered(lambda x:x.state == "event_created"):
            raise ValidationError("You are trying to process requests that have already been processed.")
        
        action =  self.env.ref("dive_center_checkin.processing_event_req_act").read()[0]
    
        action["context"] = {"default_product_id":self.mapped("product_id").ids[0],
                             'default_total_qty':sum(self.mapped("qty")),
                             'default_order_line_ids':self.mapped("sol_id.id"),
                             'default_request_ids':self.ids
                             }
        
        return action
    