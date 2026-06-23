import { _t } from "@web/core/l10n/translation";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { UpdateRatePopup } from "../../popups/update_rate_popup";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { useService } from "@web/core/utils/hooks";
import { onWillUnmount } from "@odoo/owl";
import { useState } from "@odoo/owl";


patch(PaymentScreen.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.state = useState({ is_payment_pricelist: true, });
        this.dialog = useService("dialog");
        if (!this.pos.config.sh_enable_payment_in_pricelist) {
            this.currentOrder.set_pricelist(this.pos.config.pricelist_id)
            this.pos.sh_active_currency = this.currentOrder.pricelist_id.currency_id

        } else {
            this.currentOrder.set_pricelist(this.currentOrder.get_sh_selected_pricelist())
            this.pos.sh_active_currency = this.currentOrder.pricelist_id.currency_id
            this.currentOrder.set_toggle_checked_pricelist(this.currentOrder.get_sh_selected_pricelist())
        }
    },
    changeCheckbox() {
        if (this.state.is_payment_pricelist) {
            const pricelist = this.pos.config.pricelist_id
            this.currentOrder.set_pricelist(pricelist)
            this.pos.sh_active_currency = pricelist?.currency_id
            this.currentOrder.set_toggle_checked_pricelist(pricelist)
        } else {
            this.currentOrder.set_pricelist(this.currentOrder.get_sh_selected_pricelist())
            this.pos.sh_active_currency = this.currentOrder.get_sh_selected_pricelist()?.currency_id
            this.currentOrder.set_toggle_checked_pricelist(this.currentOrder.get_sh_selected_pricelist())
        }
        this.state.is_payment_pricelist = !this.state.is_payment_pricelist
    },
    async updateRate() {
        const cur_rate = await makeAwaitable(this.dialog, UpdateRatePopup, {
            title: _t(" Update Currency Rate "),
        });
        if (cur_rate) {
            console.log('this.pos.get_order().pricelist_id =============>', this.pos.get_order().pricelist_id);
            this.pos.get_order().pricelist_id.currency_id.rate = Number.parseFloat(cur_rate)
            this.pos.get_order().set_pricelist(this.pos.get_order().pricelist_id)
            this.sh_active_currency = this.pos.get_order().pricelist_id.currency_id

        }

    },

    async validateOrder(isForceValidate) {
        // Set the selected pricelist to the order
        if (this.pos.is_sh_pos_multi_pricelist) {


            const from_currency = this.pos.get_order().pricelist_id?.currency_id
            const currency = this.pos.config.pricelist_id.currency_id
            const order = this.pos.get_order();
            if (this.pos.config.sh_enable_payment_in_pricelist && (this.pos.get_order().get_toggle_checked_pricelist() != this.pos.config.pricelist_id)) {
                order.payment_ids.forEach(p => {
                    p.amount = this.pos.convert_currency(currency, from_currency, p.amount);
                });
            }
            this.pos.get_order().set_pricelist(this.pos.config.pricelist_id);
            this.pos.sh_active_currency = this.pos.get_order().pricelist_id.currency_id


            await super.validateOrder(isForceValidate);

            // After order validation, update payment lines based on the pricelist
            this.pos.sh_change = this.currentOrder.get_change();

            this.pos.get_order().set_pricelist(this.currentOrder.get_sh_selected_pricelist());
            this.pos.sh_active_currency = this.pos.get_order().pricelist_id.currency_id
            const latest_currency = this.currentOrder.get_sh_selected_pricelist().currency_id
            if (this.pos.config.sh_enable_payment_in_pricelist && (this.pos.get_order().get_toggle_checked_pricelist() != this.pos.config.pricelist_id)) {
                order.payment_ids.forEach(p => {
                    p.amount = this.pos.convert_currency(latest_currency, currency, p.amount);
                });
            }
        } else {
            await super.validateOrder()
        }

    }
    ,

});