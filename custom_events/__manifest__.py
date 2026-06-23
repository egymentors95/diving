{
    'name': 'Custom Events Fields',
    'version': '1.0',
    'depends': ['event','sale_management','event_sale','contacts','fleet','report_xlsx'],
    'data': [
        'security/ir.model.access.csv',
        'views/events.xml',
        'views/attendance_view.xml',
        'views/hotel.xml',
        'views/fleet_view.xml',
        'reports/event_report.xml',
        'reports/event_template.xml',
        'reports/event_hotel_booking_xlsx.xml'
    ],
    'installable': True,
}
