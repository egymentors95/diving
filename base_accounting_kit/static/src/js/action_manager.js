/** @odoo-module*/
import { registry } from "@web/core/registry";
import { download } from "@web/core/network/download";
import { BlockUI, unblockUI } from "@web/core/ui/block_ui";

// قائمة بأسماء التقارير الخاصة بموديول الحسابات فقط
const ACCOUNTING_REPORTS = [
    'account_bank_book',
    'account_day_book',
    'account_cash_book',
    'account_asset_report',
    'account_report_partner_ledger',
    'account_aged_partner_balance',
    'financial_report',
    'account_financial_report',
    'account_tax_report'
];

registry.category('ir.actions.report handlers').add('xlsx_accounting_kit', async (action) => {
    // التحقق: هل التقرير من نوع xlsx وهل هو موجود ضمن قائمة تقارير الحسابات؟
    if (action.report_type === 'xlsx' && _isAccountingReport(action)) {
        BlockUI;
        await download({
            url: '/xlsx_report',
            data: action.data,
            // معالجة الأخطاء
            error: (error) => {
                console.error("Accounting Kit Report Error:", error);
                // محاولة استدعاء crash_manager إذا كان متاحاً في السياق، وإلا طباعة الخطأ
                if (typeof self !== 'undefined' && self.call) {
                    self.call('crash_manager', 'rpc_error', error);
                }
            },
            complete: () => unblockUI,
        });
        return true; // نؤكد أننا قمنا بمعالجة هذا التقرير
    }
    // إذا لم يكن تقرير حسابات، نترك الأمر للمعالجات الأخرى (مثل report_xlsx)
    return false;
});

function _isAccountingReport(action) {
    // 1. فحص الاسم المباشر للتقرير
    if (ACCOUNTING_REPORTS.includes(action.report_name)) {
        return true;
    }
    // 2. فحص ما إذا كان الـ xml_id يحتوي على اسم الموديول (فحص إضافي للأمان)
    if (action.xml_id && action.xml_id.includes('base_accounting_kit')) {
        return true;
    }
    return false;
}