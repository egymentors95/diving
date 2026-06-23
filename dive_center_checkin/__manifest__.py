# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Dive Center Check-in',
    'version': '1.0',
    'summary': '',
    'description': """
    """,
    'depends': ['sale', 'survey', 'portal','event_sale','survey_upload_file'],
    'data': [
        'data/event_report.xml',
        'data/med_form_survey.xml',
        'views/med_form_print.xml',
        'views/med_form.xml',
        'data/data.xml',
        'views/event_req.xml',
        'wizard/event_config.xml',
        'security/ir.model.access.csv',
      'data/survey_form.xml',
      'wizard/process_event_request.xml',
      'views/product.xml',
      'data/email_template.xml',
      'views/survey.xml'
    ],
    
    'assets': {
    'web.assets_backend': [
        'dive_center_checkin/static/src/js/event.js',
    ],
},
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
