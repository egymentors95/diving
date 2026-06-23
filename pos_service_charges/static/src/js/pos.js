import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { onMounted, useRef, useState } from "@odoo/owl";
import { PosOrder} from "@point_of_sale/app/models/pos_order";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { NumberPopup } from "@point_of_sale/app/utils/input_popups/number_popup";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";


import {
    formatFloat,
    roundDecimals as round_di,
    roundPrecision as round_pr,
    floatIsZero,
} from "@web/core/utils/numbers";

patch(ControlButtons.prototype, {
    async edit_info() {
        const selectedOrder = this.pos.get_order();
        this.dialog.add(NumberPopup, {
            title: _t("New amount"),
            // buttons: enhancedButtons(),
            startingValue: this.pos.config.discount_pc,
            getPayload: (num) => {
                const val = Math.max(0, Math.min(100, parseFloat(num)));
                this.apply_discount(val);
            },
        });
    },
    apply_discount(pc) {
        const order = this.pos.get_order();
        const lines = order.get_orderlines();
        const product = this.pos.config.service_product_id;
        if (product === undefined) {
            this.dialog.add(AlertDialog, {
                title: _t("No Service product found"),
                body: _t("The Service product seems misconfigured. Make sure it is flagged as 'Can be Sold' and 'Available in Point of Sale'."),
            });
            return;
        }

        // Remove existing discounts
            lines.filter((line) => line.get_product() === product).forEach((line) => line.delete());

            var service = pc;
            if(this.pos.config.charges_type == 'percent'){
              var service =  pc / 100.0 * order.get_total_without_tax();
            }

            if( service > 0 ){
                this.pos.addLineToCurrentOrder(
                    { product_id: product, price_unit: service },
                    {}
                );
            }
    }
});