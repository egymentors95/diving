from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AccountInternalTransfer(models.Model):
    _name = 'account.internal.transfer'
    _description = 'Account Internal Transfer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'
    _rec_name = 'label'

    label = fields.Char(
        string='Label',
        required=True,
        help="Description or reference for this internal transfer"
    )
    
    date = fields.Date(
        string='Date',
        required=True,
        default=fields.Date.context_today,
        help="Date of the internal transfer"
    )
    
    source_journal_id = fields.Many2one(
        'account.journal',
        string='Source Journal',
        required=True,
        domain="[('type', 'in', ['bank', 'cash'])]",
        help="Journal from which the amount will be transferred"
    )
    
    destination_journal_id = fields.Many2one(
        'account.journal',
        string='Destination Journal',
        required=True,
        domain="[('type', 'in', ['bank', 'cash'])]",
        help="Journal to which the amount will be transferred"
    )
    
    amount = fields.Monetary(
        string='Amount',
        required=True,
        currency_field='currency_id',
        help="Amount to transfer"
    )
    
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        required=True,
        readonly=True,
        default=lambda self: self.env.company.currency_id
    )
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled')
    ], string='State', default='draft', tracking=True)
    
    move_id = fields.Many2one(
        'account.move',
        string='Source Journal Entry',
        readonly=True,
        help="Source journal entry created for this transfer"
    )
    
    destination_move_id = fields.Many2one(
        'account.move',
        string='Destination Journal Entry',
        readonly=True,
        help="Destination journal entry created for this transfer"
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        readonly=True,
        default=lambda self: self.env.company
    )
    
    notes = fields.Text(
        string='Notes',
        help="Additional notes for this transfer"
    )

    @api.constrains('source_journal_id', 'destination_journal_id')
    def _check_journals(self):
        for record in self:
            if record.source_journal_id == record.destination_journal_id:
                raise ValidationError(_("Source and destination journals must be different."))
    
    @api.constrains('amount')
    def _check_amount(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError(_("Amount must be greater than zero."))

    def _get_transfer_account(self, company):
        """Get the transfer account for the given company"""
        # First, check for accounts marked as transfer accounts
        transfer_account = self.env['account.account'].search([
            ('is_internal_transfer_account', '=', True),
            ('company_ids', 'in', company.id)
        ], limit=1)
        
        if transfer_account:
            return transfer_account
        
        # Search for ir.model.data with xml_id ending with 'transfer_account_id' for the company
        IrModelData = self.env['ir.model.data']
        
        # Try to find the account using XML ID pattern
        xml_id_pattern = f"account.{company.id}_transfer_account_id"
        try:
            transfer_account = self.env.ref(xml_id_pattern)
            if company in transfer_account.company_ids:
                return transfer_account
        except ValueError:
            pass
        
        # Fallback: search for any transfer account XML ID that matches the company
        model_data_records = IrModelData.search([
            ('model', '=', 'account.account'),
            ('name', 'like', '%transfer_account_id')
        ])
        
        for data_record in model_data_records:
            try:
                account = self.env[data_record.model].browse(data_record.res_id)
                if account.exists() and company in account.company_ids:
                    return account
            except:
                continue
        
        # Search for accounts ending with "liquidity_transfer"
        model_data_records = IrModelData.search([
            ('model', '=', 'account.account'),
            ('name', 'like', '%liquidity_transfer')
        ])
        
        for data_record in model_data_records:
            try:
                account = self.env[data_record.model].browse(data_record.res_id)
                if account.exists() and company in account.company_ids:
                    return account
            except:
                continue
        
        return False

    # def action_confirm(self):
    #     """Confirm the transfer and create two journal entries"""
    #     for record in self:
    #         if record.state != 'draft':
    #             continue
    #
    #         # Get the transfer account for the company
    #         transfer_account = self._get_transfer_account(record.company_id)
    #         if not transfer_account:
    #             raise ValidationError(_(
    #                 "No transfer account found for company %s.\n\n"
    #                 "Please mark one of your liquidity accounts as a transfer account by:\n"
    #                 "1. Go to Accounting → Configuration → Chart of Accounts\n"
    #                 "2. Find your preferred liquidity account (Bank/Cash)\n"
    #                 "3. Edit the account and check 'Internal Transfer Account'\n"
    #                 "4. Save and retry the transfer"
    #             ) % record.company_id.name)
    #
    #         # First journal entry: Credit source journal, Debit liquidity account
    #         source_move_vals = {
    #             'journal_id': record.source_journal_id.id,
    #             'date': record.date,
    #             'ref': f"Internal Transfer OUT: {record.label}",
    #             'company_id': record.company_id.id,
    #             'line_ids': [
    #                 # Credit source journal (money going out)
    #                 (0, 0, {
    #                     'account_id': record.source_journal_id.default_account_id.id,
    #                     'credit': record.amount,
    #                     'debit': 0,
    #                     'name': f"Internal Transfer OUT: {record.label}",
    #                     'currency_id': record.currency_id.id,
    #                 }),
    #                 # Debit liquidity/transfer account
    #                 (0, 0, {
    #                     'account_id': transfer_account.id,
    #                     'debit': record.amount,
    #                     'credit': 0,
    #                     'name': f"Internal Transfer OUT: {record.label}",
    #                     'currency_id': record.currency_id.id,
    #                 })
    #             ]
    #         }
    #
    #         # Second journal entry: Credit liquidity account, Debit destination journal
    #         destination_move_vals = {
    #             'journal_id': record.destination_journal_id.id,
    #             'date': record.date,
    #             'ref': f"Internal Transfer IN: {record.label}",
    #             'company_id': record.company_id.id,
    #             'line_ids': [
    #                 # Credit liquidity/transfer account
    #                 (0, 0, {
    #                     'account_id': transfer_account.id,
    #                     'credit': record.amount,
    #                     'debit': 0,
    #                     'name': f"Internal Transfer IN: {record.label}",
    #                     'currency_id': record.currency_id.id,
    #                 }),
    #                 # Debit destination journal (money coming in)
    #                 (0, 0, {
    #                     'account_id': record.destination_journal_id.default_account_id.id,
    #                     'debit': record.amount,
    #                     'credit': 0,
    #                     'name': f"Internal Transfer IN: {record.label}",
    #                     'currency_id': record.currency_id.id,
    #                 })
    #             ]
    #         }
    #
    #         # Create and post both journal entries
    #         source_move = self.env['account.move'].create(source_move_vals)
    #         destination_move = self.env['account.move'].create(destination_move_vals)
    #
    #         source_move.action_post()
    #         destination_move.action_post()
    #
    #         # Reconcile the liquidity account lines
    #         liquidity_lines = source_move.line_ids.filtered(lambda l: l.account_id == transfer_account)
    #         liquidity_lines += destination_move.line_ids.filtered(lambda l: l.account_id == transfer_account)
    #
    #         if liquidity_lines:
    #             liquidity_lines.reconcile()
    #
    #         record.write({
    #             'state': 'confirmed',
    #             'move_id': source_move.id,  # Store reference to the source move
    #             'destination_move_id': destination_move.id  # Store reference to the destination move
    #         })
    #
    #     return True
    def action_confirm(self):
        """Confirm the transfer and create two journal entries"""
        for record in self:
            if record.state != 'draft':
                continue

            # Get the transfer account for the company
            transfer_account = self._get_transfer_account(record.company_id)
            if not transfer_account:
                raise ValidationError(_("No transfer account found for company %s.\n\n"
                                        "Please configure a transfer account.") % record.company_id.name)

            # Get the company currency and the transfer currency
            company_currency = record.company_id.currency_id
            foreign_currency = record.currency_id

            # Convert the amount to the company currency
            amount_company = foreign_currency._convert(record.amount, company_currency, record.company_id, record.date)

            # ---------------- OUT ----------------
            source_move_vals = {
                'journal_id': record.source_journal_id.id,
                'date': record.date,
                'ref': f"Internal Transfer OUT: {record.label}",
                'company_id': record.company_id.id,
                'line_ids': [
                    # Credit source account (money going out)
                    (0, 0, {
                        'account_id': record.source_journal_id.default_account_id.id,
                        'credit': amount_company,
                        'debit': 0,
                        'name': f"Internal Transfer OUT: {record.label}",
                        'currency_id': foreign_currency.id,
                        'amount_currency': -record.amount,  # Negative value for credit
                    }),
                    # Debit transfer account
                    (0, 0, {
                        'account_id': transfer_account.id,
                        'debit': amount_company,
                        'credit': 0,
                        'name': f"Internal Transfer OUT: {record.label}",
                        'currency_id': foreign_currency.id,
                        'amount_currency': record.amount,  # Positive value for debit
                    }),
                ]
            }

            # ---------------- IN ----------------
            destination_move_vals = {
                'journal_id': record.destination_journal_id.id,
                'date': record.date,
                'ref': f"Internal Transfer IN: {record.label}",
                'company_id': record.company_id.id,
                'line_ids': [
                    # Credit transfer account (money coming in)
                    (0, 0, {
                        'account_id': transfer_account.id,
                        'credit': amount_company,
                        'debit': 0,
                        'name': f"Internal Transfer IN: {record.label}",
                        'currency_id': foreign_currency.id,
                        'amount_currency': -record.amount,  # Negative value for credit
                    }),
                    # Debit destination journal (money coming in)
                    (0, 0, {
                        'account_id': record.destination_journal_id.default_account_id.id,
                        'debit': amount_company,
                        'credit': 0,
                        'name': f"Internal Transfer IN: {record.label}",
                        'currency_id': foreign_currency.id,
                        'amount_currency': record.amount,  # Positive value for debit
                    }),
                ]
            }

            # Create and post both journal entries
            source_move = self.env['account.move'].create(source_move_vals)
            destination_move = self.env['account.move'].create(destination_move_vals)

            source_move.action_post()
            destination_move.action_post()

            # Reconcile the liquidity account lines
            liquidity_lines = source_move.line_ids.filtered(lambda l: l.account_id == transfer_account)
            liquidity_lines += destination_move.line_ids.filtered(lambda l: l.account_id == transfer_account)

            if liquidity_lines:
                liquidity_lines.reconcile()

            record.write({
                'state': 'confirmed',
                'move_id': source_move.id,
                'destination_move_id': destination_move.id
            })

        return True

    def action_cancel(self):
        """Cancel the transfer"""
        for record in self:
            moves_to_cancel = []
            
            # Collect moves to cancel
            if record.move_id:
                moves_to_cancel.append(record.move_id)
            if record.destination_move_id:
                moves_to_cancel.append(record.destination_move_id)
            
            # Cancel and unlink moves
            for move in moves_to_cancel:
                if move.state == 'posted':
                    move.button_draft()
                move.button_cancel()
                move.unlink()
            
            record.write({
                'state': 'cancelled',
                'move_id': False,
                'destination_move_id': False
            })
        
        return True

    def action_reset_to_draft(self):
        """Reset to draft state"""
        for record in self:
            if record.state == 'confirmed':
                # Cancel and unlink the journal entries
                moves_to_cancel = []
                if record.move_id:
                    moves_to_cancel.append(record.move_id)
                if record.destination_move_id:
                    moves_to_cancel.append(record.destination_move_id)
                
                # Cancel and unlink moves
                for move in moves_to_cancel:
                    if move.state == 'posted':
                        move.button_draft()
                    move.button_cancel()
                    move.unlink()
                
                record.write({
                    'state': 'draft',
                    'move_id': False,
                    'destination_move_id': False
                })
        
        return True

    def action_view_journal_entries(self):
        """Open both journal entries in list view"""
        self.ensure_one()
        move_ids = []
        if self.move_id:
            move_ids.append(self.move_id.id)
        if self.destination_move_id:
            move_ids.append(self.destination_move_id.id)
        
        if not move_ids:
            return False
        
        action = self.env["ir.actions.actions"]._for_xml_id("account.action_move_journal_line")
        action.update({
            'domain': [('id', 'in', move_ids)],
            'context': {'default_journal_id': self.source_journal_id.id}
        })
        return action

    def action_view_source_move(self):
        """Open source journal entry"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Source Journal Entry',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_destination_move(self):
        """Open destination journal entry"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Destination Journal Entry',
            'res_model': 'account.move',
            'res_id': self.destination_move_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def unlink(self):
        """Prevent deletion of confirmed transfers"""
        for record in self:
            if record.state == 'confirmed':
                raise ValidationError(_("You cannot delete a confirmed transfer. Cancel it first."))
        return super().unlink()
