/** @odoo-module **/
import WebsiteSaleDaterangePicker from '@website_sale_renting/js/website_sale_renting_daterangepicker';
import { WebsiteSale } from '@website_sale/js/website_sale';
import {
    deserializeDateTime,
    serializeDateTime,
    formatDate,
    formatDateTime,
} from "@web/core/l10n/dates";
import { rpc } from "@web/core/network/rpc";
const { DateTime } = luxon;


WebsiteSale.include({
	
	
	async _check_new_dates_on_cart(){
		var combo_duration = document.querySelector("input[name=combo_num_of_days]").value
		const { start_date, end_date, values } = await rpc(
		            '/shop/cart/update_renting',
		            this._getSerializedRentingDates()
		        );
		
			if (combo_duration &&  combo_duration>0){
			var ss_date = deserializeDateTime(start_date, { tz: this.websiteTz });
			var updated_end_date = ss_date.plus({ days: parseInt(combo_duration)}).set({minutes: 0, seconds: 0 });
			const format = this._isDurationWithHours() ? formatDateTime : formatDate;
			document.querySelector("input[name=renting_end_date]").value = format(updated_end_date,{ tz: this.websiteTz })
					}
		
		
		}
	
	});

WebsiteSaleDaterangePicker.include({
	
	_getDefaultRentingDate(inputName) {
		if (inputName == 'end_date'){
			var start_date_input = 'start_date'
			var start_date = this.el.querySelector(`input[name="default_${start_date_input}"]`).value
			var combo_duration = this.el.querySelector(`input[name="combo_num_of_days"]`).value
			console.log(combo_duration &&  combo_duration>0)
			if (combo_duration &&  combo_duration>0){
				var end_date = this.startDate.plus({ days: parseInt(combo_duration)}).set({minutes: 0, seconds: 0 });
				return end_date
			}
			return this._super(...arguments);
	}
	else{
		return this._super(...arguments);
		
		}
		
		
		},
	

	})