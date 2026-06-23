import { patch } from "@web/core/utils/patch";
import { PosPayment } from "@point_of_sale/app/models/pos_payment";

patch(PosPayment.prototype, {
    export_for_printing() {
        const result = super.export_for_printing()
        if (!posmodel.config.sh_enable_payment_in_pricelist) {      
            const pricelist = posmodel.get_order().pricelist_id
            const currency = pricelist.currency_id;
            const from_currency = posmodel.config.pricelist_id.currency_id;
            result['amount'] = posmodel.convert_currency(currency, from_currency, result.amount);
        }
        return result
    }
});