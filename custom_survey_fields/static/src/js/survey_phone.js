/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

publicWidget.registry.SurveyPhoneWidget = publicWidget.Widget.extend({
    selector: '.js_question.js_phone_question',
    events: {
        'change .js_phone_country_code': '_onCountryCodeChange',
        'input .js_phone_number': '_onPhoneNumberInput',
    },

    /**
     * @override
     */
    start: function () {
        this._updateCompletePhone();
        return this._super.apply(this, arguments);
    },

    /**
     * Update complete phone when country code changes
     */
    _onCountryCodeChange: function () {
        this._updateCompletePhone();
    },

    /**
     * Update complete phone when phone number changes
     */
    _onPhoneNumberInput: function (ev) {
        // Only allow numbers
        const input = ev.currentTarget;
        input.value = input.value.replace(/[^0-9]/g, '');
        this._updateCompletePhone();
    },

    /**
     * Combine country code and phone number
     */
    _updateCompletePhone: function () {
        const countryCode = this.$('.js_phone_country_code').val();
        const phoneNumber = this.$('.js_phone_number').val();
        const completePhone = countryCode + phoneNumber;

        // Update hidden field and main input
        this.$('.js_phone_complete').val(completePhone);
        this.$('.js_phone_number').closest('form').find('input[name*="_complete"]').val(completePhone);
    },
});

export default publicWidget.registry.SurveyPhoneWidget;