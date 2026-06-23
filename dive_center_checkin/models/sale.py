# -*- coding: utf-8 -*-


from odoo import fields, models,api
from odoo.addons.web.controllers.utils import clean_action
from odoo.osv import expression
from odoo.exceptions import ValidationError
class BoxNo(models.Model):
    _name = "box.no"


    name = fields.Char("Name", required=True)
    code = fields.Char("Code", required=True)
    availability_status = fields.Selection([('available','Available'),
                                            ('reserved','Reserved')], string="Availability Status", default="available", required=True,
                                            
                                            inverse="_inv_statu")
    
    
    def _inv_statu(self):
        for rec in self.filtered(lambda x:x.availability_status =="available"):
            exist = self.env["res.partner"].search([('box_no_id','=',rec.id)],limit=1)
            exist.with_context(ts_rec=True).write({'box_no_id':False})
        
    
class RP(models.Model):
    _inherit = "res.partner"
    
    passport_id = fields.Char("Passport No")
    country_name = fields.Char("Country")
    city_name = fields.Char("City")
    nationality = fields.Char("Nationality")
    date_of_birth = fields.Date("Date of Birth")
    num_of_sumbitted_checing_forms = fields.Integer(compute="_compute_num_of_sumbitted_checing_forms")
    box_no_id = fields.Many2one("box.no", "Box No", tracking=True )
    check_out_date = fields.Date("Check-Out Date")
    hotel = fields.Char("Hotel")
    room_no = fields.Char("Room No")
    certification = fields.Char()
    
    
    
    @api.model
    @api.readonly
    def name_search(self, name='', args=None, operator='ilike', limit=100) -> list[tuple[int, str]]:
        res = super().name_search(name, args, operator, limit)
        if "diving_customer" in self._context:
            domain = expression.AND([['|',('display_name', operator, name),('box_no_id.name', operator, name)], args or []])
            records = self.search_fetch(domain, ['display_name'], limit=limit)
            return [(record.id, record.display_name) for record in records.sudo()]
            
        return res
        
    
    def _compute_display_name(self):
        super()._compute_display_name()
        if "diving_customer" in self._context:
             for rec in self.filtered(lambda x:x.box_no_id):
                rec.display_name = f"[{rec.box_no_id.name}] " + rec.name
        
    
    def _compute_num_of_sumbitted_checing_forms(self):
        for rec in self:
            rec.num_of_sumbitted_checing_forms = len(self.env["survey.user_input"].search([('partner_id','=',rec.id),
                                                  ('survey_id','=',self.env.ref("dive_center_checkin.checkin_form_survey").id)
                                                  ]))
            
    
    
    def open_submitted_checkin_form(self):
        action = self.env['ir.actions.act_window']._for_xml_id('survey.action_survey_user_input')
        recs = self.env["survey.user_input"].search([('partner_id','=',self.id),
                                                  ('survey_id','=',self.env.ref("dive_center_checkin.checkin_form_survey").id)
                                                  ])
        
        action["domain"] = [('id','in',recs.ids)]
        
        return clean_action(action, self.env)
    
    
    def write(self,vals):
        if "box_no_id" in vals and not self._context.get("ts_rec"):
            self.mapped("box_no_id").write({"availability_status":"available"})
            box = self.env["box.no"].search([('id','=',vals["box_no_id"])],limit=1)
            if box:
                box.availability_status = "reserved"
        return super().write(vals)
    
    @api.model_create_multi
    def create(self,vals):
        for val in vals:
            if val.get("box_no_id",False):
                box = self.env["box.no"].search([('id','=',val["box_no_id"])],limit=1)
                if box:
                    box.availability_status = "reserved"
                    
        return super().create(vals)
                

class SOL(models.Model):
    _inherit = "sale.order.line"
    
    
    registration_time = fields.Datetime("Registration Time", inverse="_inverse_reg_time")
    request_id = fields.Many2one("event.request")
    raise_request = fields.Boolean()
    
    @api.constrains('event_id', 'event_ticket_id', 'product_id')
    def _check_event_registration_ticket(self):
        pass
    
    def _get_available_event(self, reg_time, product, qty, whole_day=False):
        if whole_day:
            reg_time_start , reg_time_end = reg_time.replace(hour=0,minute=0,second=0),reg_time.replace(hour=23,minute=59,second=59)
        else:
            reg_time_start , reg_time_end = reg_time.replace(minute=0,second=0),reg_time.replace(minute=59,second=59)
        event_ticket = self.env["event.event.ticket"].search([('product_id','=',product.id),
                                        ('event_id.date_begin','=',reg_time),
                                        ])
        
        if event_ticket:
            available_seats = event_ticket.filtered(lambda x:x.event_id.seats_available >= line.product_uom_qty)
            if available_seats:
                return available_seats
            
        event_ticket = self.env["event.event.ticket"].search([('product_id','=',product.id),
                                            ('seats_available','>=',qty),
                                            ('event_id.date_begin','>=',reg_time_start),
                                             ('event_id.date_begin','<=',reg_time_end),
                                            ])
        if event_ticket:
            available_seats = event_ticket.filtered(lambda x:x.event_id.seats_available >= qty)
            return available_seats
        
        return False
    
    def _inverse_reg_time(self):
        event_lines = self.filtered(lambda line: line.product_id and line.product_id.service_tracking == 'event')        
        for line in event_lines.filtered(lambda x:x.registration_time and not x.event_id):
            available_seats = self._get_available_event(line.registration_time,line.product_id,line.product_uom_qty)
                     
            if available_seats:    
                line.event_ticket_id = available_seats[0].id
                line.event_id = available_seats[0].event_id.id
        for line in event_lines.filtered(lambda x:x.registration_time and x.event_id and not x.event_ticket_id):
            tick = line.event_id.event_ticket_ids.filtered(lambda x:x.product_id == line.product_id)
            line.event_ticket_id = tick
            
        
        
    
    
class Sale(models.Model):
    _inherit = "sale.order"
    
    user_input_ids = fields.One2many("survey.user_input", "sale_id", copy=False)
    checkin_survey_partiipants_count = fields.Integer(compute="_comput_partiipants_count")
    box_no_id = fields.Many2one("box.no", "Box No", tracking=True, inverse="_inverse_box" )
    check_in_by = fields.Many2one("res.partner", string="Check-In By")
    
    
    @api.onchange('box_no_id')
    def _inverse_box(self):
        for rec in self:
            rec.partner_id.box_no_id = rec.box_no_id.id
    
    @api.onchange("partner_id")
    def _change_partner_id(self):
        if self.partner_id.box_no_id:
            self.box_no_id = self.partner_id.box_no_id.id
    
    
    def _comput_partiipants_count(self):
        for rec in self:
            rec.checkin_survey_partiipants_count = len(rec.user_input_ids)
    
    def action_view_survey_participants(self):
        action = self.env['ir.actions.act_window']._for_xml_id('survey.action_survey_user_input')
        action['domain'] = [('id','in',self.user_input_ids.ids)]
        action["context"] = {}
        return {
            "name": "Check-In Survey Participants",
            "type": "ir.actions.act_window",
            "res_model": "survey.user_input",
            "domain":[('id','in',self.user_input_ids.ids)],
            "target": "current",
            "view_mode":"kanban,list,form"
        }
    
    
    def action_confirm(self):
        try:
            res = super().action_confirm()
            
        except ValidationError as e:
            if "Please make sure all your event related lines are configured" in e.__str__():
                for so in self:
                    so_lines_missing_events = so.order_line.filtered(lambda line: line.service_tracking == 'event' and not line.event_id and line.raise_request)
                    for line in so_lines_missing_events:
                        req = self.env["event.request"].create({"sol_id":line.id, "state":"draft"})
                        line.request_id = req.id
            else:
                raise ValidationError(e.__str__())
        
        survey = self.order_line.filtered(lambda x:x.product_id.survey_id)
        if survey and not self.user_input_ids :
            self = self.sudo()
            survey = survey[0].product_id.survey_id
            invitation = self.env["survey.invite"].create({"survey_id":survey.id,
                                              "sale_id":self.id,
                                              "template_id":self.env.ref("dive_center_checkin.mail_template_dive_center_invitation").id,
                                              "partner_ids":[(4,self.partner_id.id)]
                                              })
            
            invitation.action_invite()
            
        
        
        
            
    
    
    
    def write(self,vals):
        res = super().write(vals)
        if "order_line" in vals:
            for rec in self.filtered(lambda x:x.state == 'sale'):
                order_lines_needd_reg = rec.order_line.filtered(lambda x:not x.registration_ids \
                                                                and x.product_id.type == 'service' and x.product_id.service_tracking == 'event')
                
                
                order_lines_needd_reg.filtered(lambda x:x.event_id)._init_registrations()
                
                for line in order_lines_needd_reg.filtered(lambda x:not x.event_id and not x.request_id and x.raise_request):
                     req = self.env["event.request"].create({"sol_id":line.id, "state":"draft"})
                     line.request_id = req.id
                
        return res
    
    
    
    
        
        
        
    
        
