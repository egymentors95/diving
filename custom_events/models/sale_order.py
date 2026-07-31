# -*- coding: utf-8 -*-
from odoo import models, api, _
import logging

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_confirm(self):
        orders_to_confirm = self.filtered(lambda so: so.state in ['draft', 'sent'])
        res = super(SaleOrder, orders_to_confirm).action_confirm()

        # if isinstance(res, dict) and res.get('res_model') == 'registration.editor':
        #     orders_to_confirm._auto_create_event_attendees()
        #     return True

        orders_to_confirm._auto_create_event_attendees()
        return res

    def _auto_create_event_attendees(self):
        all_regs = self.env['event.registration']

        for order in self:
            event_lines = order.order_line.filtered(
                lambda l: l.product_id.service_tracking == 'event' and l.event_id
            )
            if not event_lines:
                continue

            registrations = self.env['event.registration'].read_group(
                [('sale_order_line_id', 'in', event_lines.ids)],
                ['sale_order_line_id'],
                ['sale_order_line_id']
            )
            existing_map = {
                r['sale_order_line_id'][0]: r['sale_order_line_id_count']
                for r in registrations
            }

            for line in event_lines:
                existing = existing_map.get(line.id, 0)
                print('existing', existing)
                qty_needed = int(line.product_uom_qty) - existing
                print('qty_needed', qty_needed)
                if qty_needed > 0:
                    all_regs |= self._prepare_attendees_for_line(line, qty_needed)
                else:
                    attribute_names = line.product_id.product_template_attribute_value_ids.mapped(
                        'product_attribute_value_id.name'
                    )
                    is_adult = any(n.strip().lower() == 'adult' for n in attribute_names)
                    is_child = any(n.strip().lower() == 'child' for n in attribute_names)

                    self.env['event.registration'].search([
                        ('sale_order_line_id', '=', line.id)
                    ]).write({
                        'adult': 1 if is_adult else 0,
                        'child': 1 if is_child else 0,
                    })


        # create وconfirm مرة واحدة لكل الـregistrations المجمّعة من كل الأسطر
        # if all_regs:
        #     all_regs.action_confirm()


    def _prepare_attendees_for_line(self, line, qty):
        print('qty', qty)
        attribute_names = line.product_id.product_template_attribute_value_ids.mapped(
            'product_attribute_value_id.name'
        )
        is_adult = any(n in ('Adult', 'adult') for n in attribute_names)
        is_child = any(n in ('Child', 'child') for n in attribute_names)

        vals_list = [{
            'event_id': line.event_id.id,
            'event_ticket_id': line.event_ticket_id.id if line.event_ticket_id else False,
            'partner_id': line.order_id.partner_id.id,
            'name': line.order_id.partner_id.name if i == 0 else f"{line.order_id.partner_id.name} +{i}",
            'email': line.order_id.partner_id.email if i == 0 else False,
            'phone': line.order_id.partner_id.phone if i == 0 else False,
            'sale_order_id': line.order_id.id,
            'sale_order_line_id': line.id,
            'adult': 1 if is_adult else 0,
            'child': 1 if is_child else 0,
        } for i in range(qty)]
        print('vals_list', len(vals_list))

        return self.env['event.registration'].create(vals_list) if vals_list else self.env['event.registration']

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

    # def write(self, vals):
    #     res = super().write(vals)
    #
    #     if 'product_uom_qty' in vals:
    #         for line in self:
    #             if line.product_id.service_tracking == 'event' and line.event_id:
    #                 line.order_id._auto_create_event_attendees()
    #
    #     return res


class EventRegistration(models.Model):
    _inherit = 'event.registration'

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._auto_fill_questions()
        return records

    def _auto_fill_questions(self):
        Answer = self.env['event.registration.answer']

        questions_cache = {}
        vals = []

        for reg in self:

            event = reg.event_id

            if event.id not in questions_cache:
                questions_cache[event.id] = event.question_ids

            for question in questions_cache[event.id]:
                vals.append({
                    'registration_id': reg.id,
                    'question_id': question.id,
                    'value_answer_id': question.answer_ids[:1].id if question.answer_ids else False,
                    'value_text_box': '-' if not question.answer_ids else False,
                })

        if vals:
            Answer.create(vals)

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
