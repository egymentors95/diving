import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { patch } from "@web/core/utils/patch";

patch(ReceiptScreen.prototype, {
  setup() {
        super.setup();
    },

    get currentOrder() {
        let order = this.pos.get_order();
        if (!this.pos.config.sh_enable_payment_in_pricelist) {
            this.pos.get_order().set_pricelist(this.pos.get_order().get_sh_selected_pricelist() || this.pos.get_order().pricelist_id)
        }else{
          this.pos.get_order().set_pricelist(this.pos.get_order()?.get_toggle_checked_pricelist() || this.pos.get_order().pricelist_id)  
        }
          this.pos.sh_active_currency = this.pos.get_order().pricelist_id?.currency_id
        return order;
    }
})