import { patch } from "@web/core/utils/patch";
import { PosOrder } from "@point_of_sale/app/models/pos_order";

patch(PosOrder.prototype, {
    setup() {
        super.setup(...arguments);
        this.is_pricelist_update = this.config.sh_enable_payment_in_pricelist
        this.sh_second_pricelist = this.pricelist_id || this.config.pricelist_id
    },

    set_sh_selected_pricelist(pricelist) {
        this.sh_selected_pricelist = pricelist;
    },
    get_sh_selected_pricelist() {
        return this.sh_selected_pricelist || this.config.pricelist_id;
    },

    set_toggle_checked_pricelist(checked_pricelist){
        this.sh_set_toggle_checked_pricelist = checked_pricelist;
    },
    get_toggle_checked_pricelist(){
        return this.sh_set_toggle_checked_pricelist
    },
    get taxTotals() {
        const totals = super.taxTotals;   // call parent getter
        totals['currency_id'] = this.pricelist_id?.currency_id.id
        return totals;
    },

    recomputeOrderData() {
        const pricelist = this.pricelist_id
        if (posmodel.is_sh_pos_multi_pricelist) {
            this.sh_recompute_called = true
            var currency = this.pricelist_id?.currency_id;
            var from_currency = this.config.pricelist_id?.currency_id;
            this.amount_paid = posmodel.convert_currency(from_currency, currency, this.get_total_paid());
            this.amount_tax = posmodel.convert_currency(from_currency, currency, this.get_total_tax());
            this.amount_total = posmodel.convert_currency(from_currency, currency, this.get_total_with_tax());
            this.amount_return = posmodel.convert_currency(from_currency, currency, this.get_change());
            this.lines.forEach((line) => {
                line.price_subtotal = posmodel.convert_currency(from_currency, currency, line.get_price_without_tax());
                line.price_subtotal_incl = posmodel.convert_currency(from_currency, currency, line.get_price_with_tax());
            });
            this.payment_ids.forEach((line) => {
                line.amount = posmodel.convert_currency(from_currency, currency, line.amount);
            })

        } else {
            super.recomputeOrderData()
        }
    },


 
    get currency() {
        if (this.pricelist && this.pricelist.currency_id) {
            const currency = this.pos.get_order().pricelist_id?.currency_id;
            if (currency) {
                return currency;
            }
        }
        return super.currency;
    },

    set_partner(partner) {
        super.set_partner(partner)
        if (posmodel.is_sh_pos_multi_pricelist) {
            this.set_sh_selected_pricelist(this.pricelist_id)
        }
    }

})