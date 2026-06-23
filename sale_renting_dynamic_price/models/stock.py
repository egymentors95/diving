from odoo import api, fields, models




class StockMove(models.Model):
    _inherit = "stock.move"
    
    
    def _prepare_account_move_line(self, qty, cost, credit_account_id, debit_account_id, svl_id, description):
        
        res = super()._prepare_account_move_line(qty, cost, credit_account_id, debit_account_id, svl_id, description)
        if self._context.get("is_scrap",False) and self._context.get("sc_rec",False):
            scrap_rec = self._context.get("sc_rec",False)
            for line in res:
                if len(line) == 3:
                    line[2]["analytic_distribution"]  = scrap_rec.analytic_distribution
        return res
    

class SP(models.Model):
    _name = "stock.scrap"
    _inherit = ["stock.scrap","analytic.mixin",'mail.thread']
    
    analytic_distribution = fields.Json(
    )
    
    
    
    def do_scrap(self):
        return super(SP, self.with_context(sc_rec=self)).do_scrap()
        
        
        
    