# -*- coding: utf-8 -*-
# Copyright (C) Softhealer Technologies.
from odoo import models, api, _, fields

class PosOrder(models.Model):
    _inherit = 'pos.order'

    sh_currency_id = fields.Many2one('res.currency','sh_currency_id')

