# Part of Odoo. See LICENSE file for full copyright and licensing details.

import math
from datetime import date
from odoo import api, fields, models,_
from collections import defaultdict
from datetime import datetime, timedelta, time, date as ddate
from odoo.exceptions import ValidationError

def _period_seconds(rec):
    unit = rec.unit or 'day'        
    dur  = rec.duration or 1
    base = {'hour': 3600, 'day': 86400, 'week': 7*86400, 'month': 30*86400, 'year': 365*86400}.get(unit, 86400)
    return dur * base

def _overlap(a_start, a_end, b_start, b_end):
    bs = datetime.combine(b_start, time.min) if b_start else datetime.min
    be = datetime.combine(b_end,   time.max) if b_end   else datetime.max
    return a_start < be and bs < a_end  




class ProductPricing(models.Model):
    _inherit = "product.pricing"
    
    start_date = fields.Date("Start Date")
    end_date = fields.Date("End Date")
    
    
    @api.constrains("start_date","end_date")
    def _const_date(self):
        if self.filtered(lambda x:x.start_date > x.end_date):
            raise UserError('The start date cannot be earlier than the end date.')

    
    
    
    @api.constrains(
        'product_template_id', 'pricelist_id', 'recurrence_id',
        'product_variant_ids', 'start_date', 'end_date'
    )
    def _check_unique_parameters(self):
        """
        Allow exactly one fully-open fallback (start=None and end=None) per bucket,
        and forbid overlaps among dated / semi-open ranges in the same bucket.
        Bucket = (template, pricelist|None, recurrence, variant scope ['__all__' or variant id]).
        """
        def _norm_start(d): return d or date.min
        def _norm_end(d):   return d or date.max

        for tmpl in self.mapped('product_template_id'):
            lines = tmpl.product_pricing_ids

            # 1) sanity: start <= end when both set
            for l in lines:
                if l.start_date and l.end_date and l.end_date < l.start_date:
                    raise ValidationError(_("End Date must be on or after Start Date for '%s'.") % (l.display_name,))

            # 2) bucket by scope (same as before)
            buckets = defaultdict(list)
            for line in lines.filtered(lambda r: r.recurrence_id):
                pricing_has_all_variants = (
                    line.product_template_id.product_variant_count == len(line.product_variant_ids)
                )
                variant_keys = ['__all__'] if pricing_has_all_variants or not line.product_variant_ids else line.product_variant_ids.ids
                base_key = (
                    line.product_template_id.id,
                    line.pricelist_id.id or 0,
                    line.recurrence_id.id,
                )
                for v in variant_keys:
                    buckets[base_key + (v, )].append(line)

            # 3) validate each bucket
            for key, bucket_lines in buckets.items():
                # separate fully-open fallbacks (no start and no end)
                fallbacks = [l for l in bucket_lines if not l.start_date and not l.end_date]
                dated = [l for l in bucket_lines if l.start_date or l.end_date]

                # 3a) at most one fallback
                if len(fallbacks) > 1:
                    names = ", ".join(l.display_name for l in fallbacks)
                    raise ValidationError(_(
                        "You can only have one fallback (no start/end dates) for the same variant, recurrence and pricelist.\nConflicts: %s"
                    ) % names)

                # 3b) forbid overlaps among dated/semi-open lines
                #     (fallback does NOT conflict with any dated line)
                sorted_dated = sorted(
                    dated,
                    key=lambda r: (_norm_start(r.start_date), _norm_end(r.end_date))
                )

                current_start = None
                current_end = None
                current_line = None
                for l in sorted_dated:
                    s = _norm_start(l.start_date)
                    e = _norm_end(l.end_date)

                    if current_start is None:
                        current_start, current_end, current_line = s, e, l
                        continue

                    # overlap if next start <= current end
                    if s <= current_end:
                        raise ValidationError(_(
                            "You cannot have multiple pricing for the same variant, recurrence and pricelist "
                            "that overlap in time.\nConflict between:\n- %s\n- %s"
                        ) % (current_line.display_name, l.display_name))

                    current_start, current_end, current_line = s, e, l
    


class ProductPricelist(models.Model):
    _inherit = 'product.pricelist'

    def _compute_price_rule(
        self, products, quantity, currency=None, date=False,
        start_date=None, end_date=None, **kwargs
    ):
        """Rental-season-aware:
        - If a rental window is provided and the product is rentable,
          pick among pricing lines that overlap the window.
          Dated/semi-open lines take priority; fully open (None/None) is used
          only when no dated line overlaps.
        - Otherwise, keep stock behavior.
        """

        currency = currency or self.currency_id or self.env.company.currency_id
        currency.ensure_one()
        if not products:
            return {}

        if not date:
            date = fields.Datetime.now()

        results = {}
        Pricing = self.env['product.pricing']
        company = kwargs.get('company', self.env.company)

        # Only handle rentals here; everything else will be delegated to super()
        if self._enable_rental_price(start_date, end_date):
            rental_products = products.filtered('rent_ok')

            for product in rental_products:
                # ---- DATED PATH (normal rental pricing) ----
                if start_date and end_date:
                    # 1) Gather all suitable pricing lines (Odoo helper)
                    all_pricings = Pricing._get_suitable_pricings(product, pricelist=self)

                    # 2) Split candidates:
                    #    a) dated or semi-open that overlap the rental window
                    dated_overlap = all_pricings.filtered(
                        lambda l: (l.start_date or l.end_date) and _overlap(start_date, end_date, l.start_date, l.end_date)
                    )
                    #    b) fully open fallback (start=None AND end=None)
                    open_fallback = all_pricings.filtered(lambda l: not l.start_date and not l.end_date)

                    # Prefer dated/semi-open overlap; otherwise use open fallback
                    available_pricings = dated_overlap if dated_overlap else open_fallback
                    if available_pricings:
                        # Odoo’s duration dict for the full window
                        duration_dict = Pricing._compute_duration_vals(start_date, end_date)

                        # Evaluate each candidate and keep the least expensive
                        min_price = float("inf")
                        best_line = None
                        for pricing in available_pricings:
                            unit = pricing.recurrence_id.unit
                            price = pricing._compute_price(duration_dict[unit], unit)
                            if pricing.currency_id != currency:
                                price = pricing.currency_id._convert(
                                    from_amount=price,
                                    to_currency=currency,
                                    company=company,
                                    date=fields.Date.today(),
                                )
                            if price < min_price:
                                min_price, best_line = price, pricing

                        # Store as Odoo does (rule id is not used here -> False)
                        results[product.id] = (min_price, False)
                    else:
                        # No pricing matched -> fall back to list price (as in Odoo’s code)
                        base = product.lst_price if product._name == 'product.product' else product.list_price
                        results[product.id] = (base, False)

                # ---- NO-DATE PATH (legacy/quick quote) ----
                else:
                    pricing = Pricing._get_first_suitable_pricing(product, self)
                    if pricing:
                        duration = pricing.recurrence_id.duration
                        price = pricing._compute_price(duration, pricing.recurrence_id.unit)
                        price = pricing.currency_id._convert(price, currency, company, date)
                    else:
                        price = product.lst_price if product._name == 'product.product' else product.list_price
                    results[product.id] = (price, False)

        # Merge with stock behavior for non-rental or products we didn't price above
        priced_products = self.env[products._name].browse(results.keys())
        return {
            **results,
            **super()._compute_price_rule(
                products - priced_products,
                quantity,
                currency=currency,
                date=date,
                start_date=start_date,
                end_date=end_date,
                **kwargs
            ),
        }
        
        
class PT(models.Model):
    _inherit = "product.template"
    
    
    combo_duration = fields.Integer("Combo Duration (Days)")
    
        
class SO(models.Model):
    _inherit = "sale.order"
    
    
    
    def _get_duration_period(self):
        combo_products_duration = self.order_line.filtered(lambda x:x.product_id.type == 'combo' and x.product_id.combo_duration > 0)
        if combo_products_duration:
            return combo_products_duration[0].product_id.combo_duration
        return 0