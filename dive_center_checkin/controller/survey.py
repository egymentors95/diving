# -*- coding: utf-8 -*-

# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.addons.survey.controllers.main import Survey
from odoo import http, fields, _
from odoo.exceptions import AccessError, MissingError
from odoo.http import request
from odoo.osv import expression
import binascii
import json
import logging
_logger = logging.getLogger(__name__)


class SSurvey(Survey):


    @http.route('/survey/submit/<string:survey_token>/<string:answer_token>', type='json', auth='public', website=True)
    def survey_submit(self, survey_token, answer_token, **post):
        res = super().survey_submit(survey_token, answer_token, **post)
        access_data = self._get_access_data(survey_token, answer_token, ensure_token=True)
        survey_sudo, answer_sudo = access_data['survey_sudo'], access_data['answer_sudo']
        questions, page_or_question_id = survey_sudo._get_survey_questions(answer=answer_sudo,
                                                                           page_id=post.get('page_id'),
                                                                           question_id=post.get('question_id'))
        
        invitees_questions = questions.filtered(lambda x:x.is_invitees_question)
        if not answer_sudo.sale_id and survey_sudo.id == answer_sudo.env.ref("dive_center_checkin.checkin_form_survey").id:
            contact = False
            answ =  answer_sudo.user_input_line_ids.filtered(lambda x:"Passport Number" in x.question_id.title)
            if answ:
                passport = answ[0]._get_answer_value()
                contact = survey_sudo.env["res.partner"].search([('passport_id','=',passport)],limit=1)
                if not contact:
                    vals = {"passport_id":passport}
                    name_answer = answer_sudo.user_input_line_ids.filtered(lambda x:"Name" == x.question_id.title)
                    name = name_answer._get_answer_value() if name_answer and name_answer._get_answer_value() else passport
                    
                    sname_answer = answer_sudo.user_input_line_ids.filtered(lambda x:"Surname" in x.question_id.title)
                    sname = sname_answer._get_answer_value() if sname_answer and sname_answer._get_answer_value() else ""
                    
                    name = name + " "+ sname
                    
                    
                    vals["name"] = name
                    
                    email_answer = answer_sudo.user_input_line_ids.filtered(lambda x:"E-Mail" in x.question_id.title)
                    
                    vals["email"] = email_answer._get_answer_value() if email_answer else ""
                    
                    phone_answer = answer_sudo.user_input_line_ids.filtered(lambda x:"Tel" == x.question_id.title)
                    vals["phone"] = phone_answer._get_answer_value() if phone_answer else ""
                    
                    
                    
                    city_name = answer_sudo.user_input_line_ids.filtered(lambda x:"City" == x.question_id.title)
                    vals["city"] = city_name._get_answer_value() if city_name else ""
                    
                    country_name = answer_sudo.user_input_line_ids.filtered(lambda x:"Country" == x.question_id.title)
                    vals["country_name"] = country_name._get_answer_value() if country_name else ""
                    
                    address_name = answer_sudo.user_input_line_ids.filtered(lambda x:"Address" == x.question_id.title)
                    vals["contact_address"] = address_name._get_answer_value() if address_name else ""
                    
                    nationality_name = answer_sudo.user_input_line_ids.filtered(lambda x:"Nationality" == x.question_id.title)
                    vals["nationality"] = nationality_name._get_answer_value() if nationality_name else ""
                    
                    db_name = answer_sudo.user_input_line_ids.filtered(lambda x:"Date of birth" == x.question_id.title)
                    vals["date_of_birth"] = db_name._get_answer_value() if db_name else ""
                    
                    cdate = answer_sudo.user_input_line_ids.filtered(lambda x:"Check-Out Date" == x.question_id.title)
                    
                    vals["check_out_date"] = cdate._get_answer_value() if cdate else ""
                    
                    hotel = answer_sudo.user_input_line_ids.filtered(lambda x:"Hotel" == x.question_id.title)
                    room_no = answer_sudo.user_input_line_ids.filtered(lambda x:"Room Number" == x.question_id.title)
                    certification = answer_sudo.user_input_line_ids.filtered(lambda x:"Level of License" == x.question_id.title)
                    
                    vals["hotel"] = hotel._get_answer_value() if hotel else ""
                    
                    vals["room_no"] = room_no._get_answer_value() if room_no else ""
                    
                    vals["certification"] = certification._get_answer_value() if certification else ""
                    
                    
                    contact = answer_sudo.env["res.partner"].create(vals)
                    answer_sudo.partner_id = contact.id
                certification = answer_sudo.user_input_line_ids.filtered(lambda x:"Level of License" == x.question_id.title)
                hotel = answer_sudo.user_input_line_ids.filtered(lambda x:"Hotel" == x.question_id.title)
                room_no = answer_sudo.user_input_line_ids.filtered(lambda x:"Room Number" == x.question_id.title)
                contact.write({"hotel":hotel._get_answer_value() if hotel else "","room_no":room_no._get_answer_value() if room_no else "",
                               "certification":certification._get_answer_value() if certification else ""
                               })
        
        for invitees_question in  invitees_questions:
            emails = post.get(str(invitees_question.id))
            if emails:
                for email in emails.split(","):
                    email = email.replace(" ","")
                    exist = request.env["res.partner"].sudo().search([('email','=',email)])
                    if not exist:
                        exist = request.env["res.partner"].sudo().create({"name":email.split("@") and email.split("@")[0] if email.split("@") else email,
                                                                "email":email
                                                                 })
                    invitation = request.env["survey.invite"].with_context(invitation=True).sudo().create({"survey_id":survey_sudo.id,
                                                  "sale_id":answer_sudo.sale_id.id,
                                                  "template_id":request.env.ref("dive_center_checkin.mail_template_dive_center_invitation").id,
                                                  "partner_ids":[(4,exist.id)]
                                                  })
                    
                    
                        
                
                    invitation.with_context(email_from=answer_sudo.partner_id.email).action_invite()
            
        return res
    
    
    @http.route(['/survey_signature/<string:survey_token>/<string:answer_token>/accept_json'], auth="public")
    def survey_accept_signature(self, survey_token, answer_token, access_token=None, name=None, signature=None, **kwargs):
        """Handle survey signature acceptance - JSON route"""
        access_data = self._get_access_data(survey_token, answer_token, ensure_token=True)
        survey_sudo, answer_sudo = access_data['survey_sudo'], access_data['answer_sudo']

        if signature.startswith('data:'):
            # Find the comma that separates the data URL header from the base64 data
            comma_index = signature.find(',')
            if comma_index != -1:
                signature = signature[comma_index + 1:]
                _logger.info(f"Stripped data URL prefix, new signature length: {len(signature)}")
            else:
                _logger.warning("Data URL format detected but no comma found")
        
        # Save signature data
        _logger.info(f"Saving signature for answer {answer_sudo.id}")
        answer_sudo.write({
            'signature': signature,
        })
        
