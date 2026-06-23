import { patch } from "@web/core/utils/patch";
import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { getTaxesAfterFiscalPosition, getTaxesValues } from "@point_of_sale/app/models/utils/tax_utils";


patch(PosOrderline.prototype, {
    getPriceString() {

        if (posmodel.is_sh_pos_multi_pricelist) {
            return this.get_discount_str() === "100"
                ? // free if the discount is 100
                _t("Free")
                : this.combo_line_ids.length > 0
                    ? // empty string if it is a combo parent line
                    ""
                    : posmodel.env.utils.formatCurrency(this.get_display_price(), posmodel.get_order().pricelist_id?.currency_id);
        } else {
            return super.getPriceString()
        }
    }
})