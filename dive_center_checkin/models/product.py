# -*- coding: utf-8 -*-


from odoo import fields, models


class Product(models.Model):
    _inherit = "product.template"
    
    survey_id = fields.Many2one("survey.survey")