{
    'name': 'Accounting Internal Transfer',
    'version': '18.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': 'Manage internal transfers between accounts',
    'description': """
        Account Internal Transfer
        =========================
        
        This module allows you to manage internal transfers between different accounts.
        
        Features:
        ---------
        * Create internal transfers between accounts
        * Track transfer date and amount
        * Label transfers for easy identification
        * Automatic journal entry generation
    """,
    "license": "LGPL-3",
    'author': "Kola Technologies LTD",
    'website': "https://kolapro.com",
    'depends': ['account', 'base', 'mail'],
    "price": 10.00,
    "currency": "USD",
    'data': [
        'security/ir.model.access.csv',
        'security/ir_rule.xml',
        'views/account_account_views.xml',
        'views/account_internal_transfer_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    "images": ["static/description/images/banner.png"],

}
