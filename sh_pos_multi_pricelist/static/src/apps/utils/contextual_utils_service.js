import { contextualUtilsService } from "@point_of_sale/app/utils/contextual_utils_service";
import { patch } from "@web/core/utils/patch";
import { formatCurrency as webFormatCurrency } from "@web/core/currency";

patch(contextualUtilsService, {
    start(env, { pos, localization }) {
        super.start(...arguments)
            const formatCurrency = (value, hasSymbol = true) => {
                const currency = pos.get_order().pricelist_id?.currency_id
                // var currency = pos.sh_active_currency || pos.currency
                const result = webFormatCurrency(value, currency?.id, {
                    noSymbol: !hasSymbol,
                });
                return result
            };
            env.utils['formatCurrency'] = formatCurrency
    }
})