# __manifest__.py

{
    'name': 'Survey Fields',
    'version': '18.0.1.0.0',
    'category': 'Marketing/Surveys',
    'depends': ['survey'],
    'data': [
        'views/survey_question_views.xml',
        'views/survey_templates.xml',
    ],

    'installable': True,
    'auto_install': False,
}