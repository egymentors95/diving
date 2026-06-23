from odoo import models, fields, api

class SaleDiveWizard(models.TransientModel):
    _name = "sale.dive.wizard"
    _description = "Add Dive Date & Time"

    order_id = fields.Many2one("sale.order", required=True)
    order_line_id = fields.Many2one("sale.order.line", required=True)

    dive_datetime = fields.Datetime("Dive Date & Time", required=True)
    note = fields.Char("Note")

    def action_add_dive_line(self):
        self.ensure_one()

        text = f"Dive Date & Time: {self.dive_datetime}"
        if self.note:
            text += f" — {self.note}"

        # 1) Add new line after selected line
        new_seq = self.order_line_id.sequence + 0.01

        new_line = self.order_id.order_line.create({
            "order_id": self.order_id.id,
            "sequence": new_seq,
            "display_type": "line_note",
            "name": text,
        })

        # 2) Reorder all lines with new consistent sequence
        lines = self.order_id.order_line.sorted("sequence")
        seq = 10
        for line in lines:
            line.sequence = seq
            seq += 10

        return new_line

