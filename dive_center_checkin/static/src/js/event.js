/** @odoo-module **/
import { registry } from "@web/core/registry";
import { patch } from '@web/core/utils/patch';
import { EventConfiguratorController } from "@event_sale/js/event_configurator_controller"; 
import { serializeDateTime , deserializeDateTime } from "@web/core/l10n/dates";


import { SaleOrderLineProductField } from '@sale/js/sale_product_field';


patch(SaleOrderLineProductField.prototype, {
	

	
    async _openEventConfigurator() {
		
        let actionContext = {
            'default_product_id': this.props.record.data.product_id[0],
			'default_qty':this.props.record.data.product_uom_qty[0],
			
			'default_raise_request':this.props.record.data.raise_request
        };
		
		var reg_time = this.props.record.data.registration_time
		if (reg_time){
		actionContext["default_registration_time"] = serializeDateTime(reg_time)
		}
        if (this.props.record.data.event_id) {
            actionContext.default_event_id = this.props.record.data.event_id[0];
        }
        if (this.props.record.data.event_ticket_id) {
            actionContext.default_event_ticket_id = this.props.record.data.event_ticket_id[0];
        }
        this.action.doAction(
            'event_sale.event_configurator_action',
            {
                additionalContext: actionContext,
                onClose: async (closeInfo) => {
                    if (!closeInfo || closeInfo.special) {
                        // wizard popup closed or 'Cancel' button triggered
                        if (!this.props.record.data.event_ticket_id) {
                            // remove product if event configuration was cancelled.
                            this.props.record.update({
                                [this.props.name]: undefined,
                            });
                        }
                    } else {
                        const eventConfiguration = closeInfo.eventConfiguration;
                        this.props.record.update(eventConfiguration);
                    }
                }
            }
        );
    },
	
	
	
	
});





patch(EventConfiguratorController.prototype, {

		async onRecordSaved(record) {
		      const { event_id, event_ticket_id , registration_time, raise_request} = record.data;
		      return this.action.doAction({
		          type: "ir.actions.act_window_close",
		          infos: {
		              eventConfiguration: {
		                  event_id,
		                  event_ticket_id,
						  registration_time,
						  raise_request
		              },
		          },
		      });
		  }
});


