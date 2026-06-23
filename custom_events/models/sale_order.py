# -*- coding: utf-8 -*-
from odoo import models, api
import logging

_logger = logging.getLogger(__name__)

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_confirm(self):
        orders_to_confirm = self.filtered(lambda so: so.state in ['draft', 'sent'])

        res = super(SaleOrder, orders_to_confirm).action_confirm()

        if isinstance(res, dict) and res.get('res_model') == 'registration.editor':
            for order in orders_to_confirm:
                order._auto_create_event_attendees()

            return True

        for order in orders_to_confirm:
            order._auto_create_event_attendees()

        return res
    def _auto_create_event_attendees(self):
        for order in self:
            event_lines = order.order_line.filtered(
                lambda l: l.product_id.service_tracking == 'event' and l.event_id
            )

            for line in event_lines:
                existing = self.env['event.registration'].search_count([
                    ('sale_order_line_id', '=', line.id)
                ])

                qty_needed = int(line.product_uom_qty) - existing
                if qty_needed > 0:
                    self._create_attendees_for_line(line, qty_needed)

    def _create_attendees_for_line(self, line, qty):
        vals_list = []

        for i in range(qty):
            vals_list.append({
                'event_id': line.event_id.id,
                'event_ticket_id': line.event_ticket_id.id if line.event_ticket_id else False,
                'partner_id': line.order_id.partner_id.id,
                'name': line.order_id.partner_id.name if i == 0 else f"{line.order_id.partner_id.name} +{i}",
                'email': line.order_id.partner_id.email if i == 0 else False,
                'phone': line.order_id.partner_id.phone if i == 0 else False,
                'sale_order_id': line.order_id.id,
                'sale_order_line_id': line.id,
            })

        if vals_list:
            regs = self.env['event.registration'].create(vals_list)
            regs.action_confirm()
            return regs

        return self.env['event.registration']


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _update_registrations(self, confirm=True, cancel_to_draft=False, registration_data=None, mark_as_paid=False):
        if confirm and not registration_data:
            return True

        return super(SaleOrderLine, self)._update_registrations(
            confirm=confirm,
            cancel_to_draft=cancel_to_draft,
            registration_data=registration_data,
            mark_as_paid=mark_as_paid
        )

    def write(self, vals):
        res = super().write(vals)

        if 'product_uom_qty' in vals:
            for line in self:
                if line.product_id.service_tracking == 'event' and line.event_id:
                    line.order_id._auto_create_event_attendees()

        return res



class EventRegistration(models.Model):
    _inherit = 'event.registration'

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for reg in records:
            reg._auto_fill_questions()
        return records

    def _auto_fill_questions(self):
        self.ensure_one()
        if not self.event_id:
            return

        questions = self.env['event.question'].search([
            ('event_id', '=', self.event_id.id)
        ])

        answered = self.registration_answer_ids.mapped('question_id')
        questions = questions - answered

        vals_list = []
        for q in questions:
            vals = {
                'registration_id': self.id,
                'question_id': q.id,
            }
            if q.answer_ids:
                vals['value_answer_id'] = q.answer_ids[0].id
            else:
                vals['value_text_box'] = '-'
            vals_list.append(vals)

        if vals_list:
            self.env['event.registration.answer'].create(vals_list)


    def action_cancel(self):
        """
        Override action_cancel to create a negative line in sale order
        when registration is cancelled
        """
        res = super(EventRegistration, self).action_cancel()

        for registration in self:
            # Check if this registration is linked to a sale order
            if registration.sale_order_id and registration.sale_order_line_id:
                self._create_cancellation_line(registration)

        return res

    def _create_cancellation_line(self, registration):
        """
        Create a negative sale order line for cancelled registration
        """
        # Get the original sale order line
        original_line = registration.sale_order_line_id
        sale_order = registration.sale_order_id

        # Check if sale order is in valid state (not cancelled or done)
        if sale_order.state in ['cancel', 'done']:
            _logger.warning(
                f"Cannot create cancellation line for SO {sale_order.name} "
                f"because it's in state: {sale_order.state}"
            )
            return

        # Check if a cancellation line already exists for this registration
        existing_cancel_line = self.env['sale.order.line'].search([
            ('order_id', '=', sale_order.id),
            ('name', 'ilike', f'Cancellation - {registration.name}')
        ], limit=1)

        if existing_cancel_line:
            _logger.info(f"Cancellation line already exists for registration {registration.id}")
            return

        # Prepare values for the new line
        cancellation_vals = {
            'order_id': sale_order.id,
            'product_id': original_line.product_id.id,
            'name': f"[CANCELLATION] {original_line.name} - {registration.name}",
            'product_uom_qty': -1,  # Negative quantity for cancellation
            'product_uom': original_line.product_uom.id,
            'price_unit': original_line.price_unit,
            'tax_id': [(6, 0, original_line.tax_id.ids)],
            'discount': original_line.discount,
        }

        # Add event information if available
        if hasattr(original_line, 'event_id') and original_line.event_id:
            cancellation_vals['event_id'] = original_line.event_id.id
        if hasattr(original_line, 'event_ticket_id') and original_line.event_ticket_id:
            cancellation_vals['event_ticket_id'] = original_line.event_ticket_id.id

        # Create the cancellation line
        try:
            cancellation_line = self.env['sale.order.line'].sudo().create(cancellation_vals)

            _logger.info(
                f"Created cancellation line {cancellation_line.id} "
                f"for registration {registration.id} in SO {sale_order.name}"
            )

            # Optional: Add a note in the chatter
            sale_order.message_post(
                body=_(
                    "Registration cancelled: <b>%s</b><br/>"
                    "Cancellation line added with quantity: -1"
                ) % registration.name,
                subject=_("Registration Cancelled")
            )

            return cancellation_line

        except Exception as e:
            _logger.error(
                f"Failed to create cancellation line for registration {registration.id}: {str(e)}"
            )
            return False