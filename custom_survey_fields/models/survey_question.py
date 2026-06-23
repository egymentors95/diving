
from odoo import models, fields, api


class SurveyQuestion(models.Model):
    _inherit = 'survey.question'

    question_type = fields.Selection(
        selection_add=[
            ('dropdown', 'Dropdown List'),
            ('phone', 'Phone Number'),
        ],

    )
    # nationality_ids = fields.Many2many('res.country', string="Nationalities")


    @api.onchange('question_type')
    def _onchange_question_type(self):
        """ عند تغيير نوع السؤال إلى 'dropdown'، جلب القيم تلقائيًا من res.country """
        if self.question_type == 'dropdown':
            if not self.suggested_answer_ids:
                print(f"Debug: No suggested answers, loading countries for dropdown question (ID: {self.id})")
                self._load_countries()
        else:
            self.suggested_answer_ids = [(5, 0, 0)]  # Reset if not dropdown
            print(f"Debug: Reset suggested_answer_ids because question_type is not 'dropdown'.")


    def _load_countries(self):
        """ جلب القيم من res.country وملء suggested_answer_ids """
        # Ensure that we don't reload countries if they are already set
        if not self.suggested_answer_ids:
            print(f"Debug: Loading countries into suggested_answer_ids for question (ID: {self.id}).")
            # مسح الاختيارات السابقة
            self.suggested_answer_ids = [(5, 0, 0)]

            # جلب كل الدول مرتبة حسب الاسم
            countries = self.env['res.country'].search([], order='name')
            print(f"Debug: Found {len(countries)} countries.")

            # إضافة الدول كإجابات مقترحة
            answer_vals = []
            for sequence, country in enumerate(countries, start=1):
                print(f"Debug: Adding country {country.name} to the answers list.")
                answer_vals.append((0, 0, {
                    'value': country.name,
                    'sequence': sequence,
                }))

            self.suggested_answer_ids = answer_vals
            print(f"Debug: Loaded {len(answer_vals)} countries into suggested_answer_ids.")
        else:
            print(f"Debug: Skipping country loading for question (ID: {self.id}) as suggested_answer_ids are already set.")


    @api.model_create_multi
    def create(self, vals_list):
        """ تلقائيًا تحميل الدول عند إنشاء السؤال """
        print(f"Debug: Creating {len(vals_list)} survey questions.")
        records = super(SurveyQuestion, self).create(vals_list)
        for record in records:
            if record.question_type == 'dropdown' and not record.suggested_answer_ids:
                print(f"Debug: Loading countries for dropdown question (ID: {record.id})")
                record._load_countries()
        return records



class SurveyUserInput(models.Model):
    _inherit = 'survey.user_input'

    class SurveyUserInput(models.Model):
        _inherit = 'survey.user_input'

        def _save_line_choice(self, question, old_answers, answers, comment):
            """Override للتعامل مع dropdown type"""
            # Handle dropdown same as simple_choice
            if question.question_type == 'dropdown':
                # نفس logic الـ simple_choice
                if not isinstance(answers, list):
                    answers = [answers]
                if not answers:
                    answers = [False]

                vals_list = []
                if not question.comment_count_as_answer or not question.comments_allowed or not comment:
                    vals_list = [self._get_line_answer_values(question, answer, {'suggested_answer_id': int(answer)})
                                 for answer in answers if answer]

                if question.comments_allowed and comment:
                    vals_list.append(self._get_line_answer_values(question, False, {'value_char_box': comment}))

                # Remove old answers
                old_answers.sudo().unlink()

                # Create new answers
                if vals_list:
                    return self.env['survey.user_input.line'].sudo().create(vals_list)

                return self.env['survey.user_input.line']

            # Call parent for other types
            return super()._save_line_choice(question, old_answers, answers, comment)

        def _save_line_phone(self, question, old_answers, answer, comment):
            """Save phone number with validation"""
            # Validate phone format (should be: +XXX followed by digits)
            if answer:
                # Remove any spaces or special characters except +
                clean_phone = re.sub(r'[^\d+]', '', str(answer))

                # Basic validation: starts with + and has at least 10 digits
                if not clean_phone.startswith('+') or len(clean_phone) < 11:
                    return self.env['survey.user_input.line']

                vals = self._get_line_answer_values(question, answer, {'value_char_box': clean_phone})
                if comment:
                    vals['value_char_box'] = clean_phone + ' | ' + comment

                # Remove old answers
                old_answers.sudo().unlink()

                # Create new answer
                return self.env['survey.user_input.line'].sudo().create(vals)

            return self.env['survey.user_input.line']

        def _save_lines(self, question, answer, comment=None, overwrite_existing=False):
            """Override للتعامل مع dropdown و phone types"""
            old_answers = self.env['survey.user_input.line'].search([
                ('user_input_id', '=', self.id),
                ('question_id', '=', question.id)
            ])

            # Handle dropdown as choice type
            if question.question_type == 'dropdown':
                return self._save_line_choice(question, old_answers, answer, comment)

            # Handle phone type
            if question.question_type == 'phone':
                return self._save_line_phone(question, old_answers, answer, comment)

            # Call parent for other types
            return super()._save_lines(question, answer, comment, overwrite_existing)