# -*- coding: utf-8 -*-
{
    'name': "Rental Dynamic Prices",
    'summary': "Manage dynamic rental prices",
    'description': """
    """,
    'category': 'Sales/Sales',
    'sequence': 160,
    'version': '1.0',
    'depends': ['sale','sale_renting','website_sale_renting','stock_account'],

    'data': [
        'views/stock.xml',
        'views/product_template_views.xml',
        'views/templates.xml'
    ],
    
    'assets': {
        'web.assets_frontend': [
            'sale_renting_dynamic_price/static/src/sales_renting_date.js'
            ]},
    
    'application': True,
}
