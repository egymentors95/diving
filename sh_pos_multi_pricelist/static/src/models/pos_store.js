import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { roundPrecision as round_pr } from "@web/core/utils/numbers";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { ActionScreen } from "@point_of_sale/app/screens/action_screen";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";

patch(PosStore.prototype, {
    async setup() {
        await super.setup(...arguments)
        this.is_sh_pos_multi_pricelist = Boolean('sh_enable_payment_in_pricelist' in this.config)
        // if (this.config && this.config.pricelist_id && this.config.sh_enable_payment_in_pricelist && this.get_order()) {
            this.sh_active_currency = this.get_order()?.pricelist_id?.currency_id || this.currency
            this.currency = this.get_order()?.pricelist_id?.currency_id || this.currency
        // }
    },
    convert_currency(currency, from_currency, amount) {
    amount = parseFloat(amount) * (parseFloat(currency.rate) / parseFloat(from_currency.rate));
    return round_pr(amount, this.currency.rounding);
    },
    async selectPricelist(pricelist) {
        await super.selectPricelist(...arguments);
            this.sh_active_currency = pricelist.currency_id
            this.get_order().set_sh_selected_pricelist(pricelist)
            this.currency = pricelist.currency_id
    },


    add_new_order() {
        const order = super.add_new_order(...arguments);
        this.sh_active_currency = order.pricelist_id?.currency_id || this.currency
        return order;
    },

    afterOrderDeletion() {
        super.afterOrderDeletion()
        this.sh_active_currency = this.get_order().pricelist_id.currency_id
    },


    async onClickBackButton() {
        super.onClickBackButton();
        if (this.mobile_pane == "left" || [PaymentScreen, ActionScreen].includes(this.mainScreen.component))
        {
            this.mobile_pane = this.mainScreen.component === PaymentScreen ? "left" : "right";
            this.is_payment_screen_open = false;
            const condition = (this.config && this.config.pricelist_id && this.get_order().get_sh_selected_pricelist() && this.config.pricelist_id.id != this.get_order().get_sh_selected_pricelist().id) || ( !this.config.sh_enable_payment_in_pricelist);
            if (condition) {
                this.get_order().set_pricelist(this.get_order().get_sh_selected_pricelist() || this.get_order().pricelist_id)
                this.sh_active_currency = this.get_order().pricelist_id.currency_id
            }
            this.showScreen("ProductScreen");
        }
    }
})