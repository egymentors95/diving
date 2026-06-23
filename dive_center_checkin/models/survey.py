# -*- coding: utf-8 -*-


from odoo import fields, models, api


class MailRenderMixin(models.AbstractModel):
    _inherit = 'mail.render.mixin'
    
    def _render_field(self, field, res_ids, engine='inline_template',
                      compute_lang=False, set_lang=False,
                      add_context=None, options=None):
         
         
        res = super()._render_field(field,res_ids,engine,compute_lang,set_lang,add_context,options)
        if self == self.env.ref("dive_center_checkin.mail_template_dive_center_invitation") and field == "email_from":
            email = ''
            if self._context.get("email_from",''):
                email = self._context.get("email_from",'')
            elif res_ids:
                email =  self.env["survey.user_input"].browse(res_ids[0]).partner_id.email
        
            if email:
                res[res_ids[0]] = email
        return res

class Survey(models.Model):
    _inherit = "survey.survey"

    is_medical_form = fields.Boolean("Is Medical Report")
    survey_header = fields.Text("Survey Header")
    
    
class SurveyQuestion(models.Model):
    _inherit = "survey.question"
    
    is_invitees_question = fields.Boolean("Is Invitees Question")
    participant_signature_question = fields.Boolean("Participant Signature Question")
    is_directions_matrix = fields.Boolean("Is Directions Question")
    is_box_matrix =  fields.Boolean("Is Box Matrix")
    sheet_3_question = fields.Boolean("Sheet 3 box")
    sheet_3_question_with_title = fields.Boolean("Sheet 3 box")
    
class SurveyInvite(models.TransientModel):
    _inherit = 'survey.invite'
    
    sale_id = fields.Many2one("sale.order")
    
    def _prepare_answers(self, partners, emails):
        answers = super()._prepare_answers(partners, emails)
        answers.write({"sale_id":self.sale_id.id})
        if self._context.get("invitation",False):
            answers.write({"invited_by_id":self.sale_id.partner_id.id})
        return answers

class SurveyUserInput(models.Model):
    _name = "survey.user_input"
    _inherit = ["portal.mixin","survey.user_input"]
    
    partner_id = fields.Many2one(string="Customer")
    email = fields.Char(string="Customer Email", related="partner_id.email", store=True)
    sale_id = fields.Many2one("sale.order")
    invited_by_id = fields.Many2one("res.partner", readonly=True)
    invited_by_email = fields.Char(related="invited_by_id.email", readonly=True)
    signature = fields.Binary("Signature")
    box_no_id = fields.Many2one("box.no", "Box No", tracking=True )
    check_in_by = fields.Many2one("res.partner", string="Check-In By", related="sale_id.check_in_by")
    
    @api.onchange("sale_id")
    def _onchange_sale(self):
        self.box_no_id = self.sale_id.box_no_id
    
    
    def _has_to_be_signed(self):
        """Check if the survey response requires signature"""
        return True
    
    def get_portal_url(self, suffix=None, report_type=None, download=None, query_string=None, anchor=None):
        """Override to handle signature acceptance URL"""
        if suffix == '/accept':
            return f'/survey_signature/{self.survey_id.access_token}/{self.access_token}/accept'
        elif suffix == '/accept_json':
            return f'/survey_signature/{self.survey_id.access_token}/{self.access_token}/accept_json'
        return super().get_portal_url(suffix=suffix, report_type=report_type, download=download, query_string=query_string, anchor=anchor)


    
    
    