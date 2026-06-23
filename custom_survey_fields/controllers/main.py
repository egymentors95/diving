# controllers/survey_controller.py

from odoo import http
from odoo.addons.survey.controllers.main import Survey


class SurveyDropdown(Survey):

    def _prepare_question_answers(self, question, answer_data):
        res = super()._prepare_question_answers(question, answer_data)

        if question.question_type == 'dropdown':
            # معالجة خاصة لو محتاج
            pass

        return res