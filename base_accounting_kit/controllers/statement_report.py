# -*- coding: utf-8 -*-
import json
from odoo import http
from odoo.http import content_disposition, request
from odoo.tools import html_escape

class XLSXReportController(http.Controller):
    """ Controller for xlsx report """

    @http.route('/xlsx_report', type='http', auth='user', methods=['POST'], csrf=False)
    def get_report_xlsx(self, model, data, output_format, report_name, report_action, **kw):
        """
        Generate an XLSX report based on the provided data.
        Updated to accept **kw for Odoo 18 compatibility.
        """
        uid = request.session.uid
        report_obj = request.env[model].with_user(uid)
        token = 'dummy-because-api-expects-one'
        try:
            if output_format == 'xlsx':
                response = request.make_response(
                    None,
                    headers=[
                        ('Content-Type', 'application/vnd.ms-excel'),
                        ('Content-Disposition',
                         content_disposition(report_name + '.xlsx'))
                    ]
                )
                # التحقق مما إذا كان الموديل يدعم هذا النوع من التقارير قبل الاستدعاء
                if hasattr(report_obj, 'get_xlsx_report'):
                    report_obj.get_xlsx_report(data, response, report_name, report_action)
                else:
                    # في حالة عدم وجود الدالة (مثل تقاريرك الخاصة)، نرجع رسالة خطأ بدلاً من الانهيار
                    return request.make_response("Error: This model does not support base_accounting_kit xlsx reports.")
            
            response.set_cookie('fileToken', token)
            return response
        except Exception as e:
            se = http.serialize_exception(e)
            error = {
                'code': 200,
                'message': 'Odoo Server Error',
                'data': se
            }
            return request.make_response(html_escape(json.dumps(error)))