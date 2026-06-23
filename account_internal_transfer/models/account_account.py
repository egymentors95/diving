from odoo import fields, models


class AccountAccount(models.Model):
    _inherit = 'account.account'

    is_internal_transfer_account = fields.Boolean(
        string='Internal Transfer Account',
        default=False,
        help="Check this box to mark this account as the default account for internal transfers. "
             "This account will be used as an intermediate account when transferring funds "
             "between different journals (banks, cash registers, etc.)."
    )
