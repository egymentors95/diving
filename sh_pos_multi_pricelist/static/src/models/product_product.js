import { patch } from "@web/core/utils/patch";
import { ProductProduct } from "@point_of_sale/app/models/product_product";


patch(ProductProduct.prototype, {
    get_price(pricelist, quantity, price_extra = 0, recurring = false) {
        let price = super.get_price(...arguments)
        let order = posmodel.get_order()
        if (order && order.pricelist_id && posmodel && posmodel.config) {
            // if (posmodel.config.sh_enable_payment_in_pricelist && posmodel.config.pricelist_id && pricelist && posmodel.config.pricelist_id.id != pricelist.id) {
            var currency = order.pricelist_id.currency_id;
            var from_currency = posmodel.config.currency_id;
            let converted_price = price

            const rule = this.getPricelistRule(pricelist, quantity);
            if (!rule) {
                converted_price = posmodel.convert_currency(currency, from_currency, price)
            }
            return converted_price
        } else {
            return price
        }
    }
});

