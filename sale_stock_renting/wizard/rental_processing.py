# -*- coding: utf-8 -*-
from markupsafe import Markup
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class RentalProcessing(models.TransientModel):
    _inherit = 'rental.order.wizard'

    has_tracked_lines = fields.Boolean(
        string="Has lines with tracked products", compute='_compute_has_tracked_lines')

    has_lines_missing_stock = fields.Boolean(
        string="Has lines whose products have insufficient stock", compute="_compute_has_lines_missing_stock")

    @api.depends('rental_wizard_line_ids')
    def _compute_has_tracked_lines(self):
        for wizard in self:
            wizard.has_tracked_lines = any(line.tracking == 'serial' for line in wizard.rental_wizard_line_ids)

    @api.depends('rental_wizard_line_ids.qty_delivered')
    def _compute_has_lines_missing_stock(self):
        for wizard in self:
            wizard.has_lines_missing_stock = any(line.is_product_storable and line.status == 'pickup' and line.qty_delivered > line.qty_available for line in wizard.rental_wizard_line_ids)


class RentalProcessingLine(models.TransientModel):
    _inherit = 'rental.order.wizard.line'

    qty_available = fields.Float(string="Available", default=0.0)
    is_product_storable = fields.Boolean(compute="_compute_is_product_storable")
    tracking = fields.Selection(related='product_id.tracking')
    
    pickeable_lot_ids = fields.Many2many('stock.lot', 'wizard_pickeable_serial', store=False)
    returnable_lot_ids = fields.Many2many('stock.lot', 'wizard_returnable_serial', store=False)
    pickedup_lot_ids = fields.Many2many('stock.lot', 'wizard_pickedup_serial', domain="[('id', 'in', pickeable_lot_ids)]")
    returned_lot_ids = fields.Many2many('stock.lot', 'wizard_returned_serial', domain="[('id', 'in', returnable_lot_ids)]")

    def _default_wizard_line_vals(self, line, status):
        default_line_vals = super(RentalProcessingLine, self)._default_wizard_line_vals(line, status)
        default_line_vals.update({'tracking': line.product_id.tracking})
        
        pickeable_lots = self.env['stock.lot']
        returnable_lots = self.env['stock.lot']
        reserved_lots = line.reserved_lot_ids
        pickedup_lots = line.pickedup_lot_ids
        returned_lots = line.returned_lot_ids

        if status == 'pickup':
            if line.product_id.tracking == 'serial':
                rentable_lots = self.env['stock.lot']._get_available_lots(line.product_id, line.order_id.warehouse_id.lot_stock_id)
                rented_lots = line.product_id._get_unavailable_lots(fields.Datetime.now(), line.return_date, ignored_soline_id=line.id, warehouse_id=line.order_id.warehouse_id.id)
                if pickedup_lots: rented_lots += pickedup_lots
                if returned_lots: rented_lots += returned_lots
                pickeable_lots = rentable_lots - rented_lots
                reserved_lots = reserved_lots & pickeable_lots
                default_line_vals.update({'qty_delivered': len(reserved_lots)})

            if line.product_id.is_storable:
                default_line_vals.update({
                    'qty_available': line.product_id.with_context(
                        from_date=max(line.reservation_begin, fields.Datetime.now()),
                        to_date=line.return_date,
                        warehouse_id=line.order_id.warehouse_id.id).qty_available,
                    'is_product_storable': True
                })

            default_line_vals.update({
                'pickedup_lot_ids': [(6, 0, reserved_lots.ids)],
                'returned_lot_ids': [(6, 0, returned_lots.ids)],
                'pickeable_lot_ids': [(6, 0, pickeable_lots.ids)],
                'returnable_lot_ids': [(6, 0, returnable_lots.ids)]
            })
        elif status == 'return':
            returnable_lots = pickedup_lots - returned_lots
            default_line_vals.update({
                'pickedup_lot_ids': [(6, 0, pickedup_lots.ids)],
                'returned_lot_ids': [(6, 0, returnable_lots.ids)],
                'pickeable_lot_ids': [(6, 0, pickeable_lots.ids)],
                'returnable_lot_ids': [(6, 0, returnable_lots.ids)]
            })
        return default_line_vals

    @api.depends('product_id')
    def _compute_is_product_storable(self):
        for line in self:
            line.is_product_storable = line.product_id and line.product_id.is_storable

    @api.onchange('pickedup_lot_ids')
    def _onchange_pickedup_lot_ids(self):
        self.qty_delivered = len(self.pickedup_lot_ids)

    @api.onchange('returned_lot_ids')
    def _onchange_returned_lot_ids(self):
        self.qty_returned = len(self.returned_lot_ids)

    @api.constrains('pickedup_lot_ids', 'qty_delivered')
    def _is_pickup_tracking_fulfilled(self):
        for wizard_line in self:
            if wizard_line.status == 'pickup' and wizard_line.tracking == 'serial':
                if wizard_line.qty_delivered != len(wizard_line.pickedup_lot_ids):
                    raise ValidationError(_("Please specify the serial numbers picked up."))

    @api.constrains('returned_lot_ids', 'qty_returned')
    def _is_return_tracking_fulfilled(self):
        for wizard_line in self:
            if wizard_line.status == 'return' and wizard_line.tracking == 'serial':
                if wizard_line.qty_returned != len(wizard_line.returned_lot_ids):
                    raise ValidationError(_("Please specify the serial numbers returned."))

    def _apply(self):
        # 1. Update Serial Numbers on Lines
        serial_lines = self.filtered(lambda line: line.tracking == 'serial')
        for line in serial_lines:
            sol = line.order_line_id
            if line.status == 'pickup':
                pickedup_lot_ids = line.pickedup_lot_ids - sol.pickedup_lot_ids
                line.write({'qty_delivered': len(pickedup_lot_ids), 'pickedup_lot_ids': [(6, 0, pickedup_lot_ids.ids)]})
            elif line.status == 'return':
                returned_lot_ids = line.returned_lot_ids - sol.returned_lot_ids
                line.write({'qty_returned': len(returned_lot_ids), 'returned_lot_ids': [(6, 0, returned_lot_ids.ids)]})

        # 2. Call Parent (Standard Sale Renting logic)
        msg = super()._apply()

        # 3. STOCK MOVEMENTS GENERATION (COMMUNITY PATCH)
        # This part ensures Stock Pickings are created and validated
        for wizard_line in self:
            order_line = wizard_line.order_line_id
            if order_line.product_id.type == 'product':
                # Determine Location and Picking Type
                warehouse = order_line.order_id.warehouse_id
                customer_loc = order_line.order_id.partner_id.property_stock_customer
                stock_loc = warehouse.lot_stock_id

                if wizard_line.status == 'pickup' and wizard_line.qty_delivered > 0:
                    picking_type = warehouse.out_type_id
                    src_loc, dest_loc = stock_loc, customer_loc
                    qty_to_process = wizard_line.qty_delivered
                    lots_to_process = wizard_line.pickedup_lot_ids
                elif wizard_line.status == 'return' and wizard_line.qty_returned > 0:
                    picking_type = warehouse.in_type_id
                    src_loc, dest_loc = customer_loc, stock_loc
                    qty_to_process = wizard_line.qty_returned
                    lots_to_process = wizard_line.returned_lot_ids
                else:
                    continue

                # Create Picking
                picking = self.env['stock.picking'].create({
                    'partner_id': order_line.order_id.partner_id.id,
                    'picking_type_id': picking_type.id,
                    'location_id': src_loc.id,
                    'location_dest_id': dest_loc.id,
                    'origin': order_line.order_id.name + " (" + wizard_line.status.title() + ")",
                })

                # Create Move
                move = self.env['stock.move'].create({
                    'name': order_line.name,
                    'product_id': order_line.product_id.id,
                    'product_uom_qty': qty_to_process,
                    'product_uom': order_line.product_uom.id,
                    'picking_id': picking.id,
                    'location_id': src_loc.id,
                    'location_dest_id': dest_loc.id,
                })

                picking.action_confirm()
                picking.action_assign()
                
                # Assign Lots/Serials if present
                if lots_to_process:
                    move.move_line_ids.unlink() # Remove auto-generated lines
                    for lot in lots_to_process:
                        self.env['stock.move.line'].create({
                            'move_id': move.id,
                            'picking_id': picking.id,
                            'product_id': order_line.product_id.id,
                            'lot_id': lot.id,
                            'qty_done': 1,
                            'location_id': src_loc.id,
                            'location_dest_id': dest_loc.id,
                            'product_uom_id': order_line.product_uom.id,
                        })
                else:
                    # For non-tracked products, set qty_done automatically
                    for line in move.move_line_ids:
                        line.qty_done = line.reserved_uom_qty

                # Validate Picking
                picking.button_validate()

        # 4. Update Lots on SOL (Original Logic)
        for line in serial_lines:
            sol = line.order_line_id
            if line.status == 'pickup':
                sol.pickedup_lot_ids |= line.pickedup_lot_ids
            elif line.status == 'return':
                sol.returned_lot_ids |= line.returned_lot_ids

        return msg

    def _generate_log_message(self):
        """Override"""
        msg = ""
        for line in self:
            order_line = line.order_line_id
            diff, old_qty, new_qty = line._get_diff()
            if diff:
                msg += Markup("<li> %s") % (order_line.product_id.display_name)
                if old_qty > 0:
                    msg += Markup(": %s -> <b> %s </b> %s ") % (old_qty, new_qty, order_line.product_uom.name)
                elif new_qty != 1 or order_line.product_uom_qty > 1.0:
                    msg += ": %s %s " % (new_qty, order_line.product_uom.name)
                if line.status == 'pickup' and line.pickedup_lot_ids:
                    msg += ": " + ', '.join(line.pickedup_lot_ids.mapped('name'))
                elif line.status == 'return' and line.returned_lot_ids:
                    msg += ": " + ', '.join(line.returned_lot_ids.mapped('name'))
                msg += Markup("<br/>")
        return msg