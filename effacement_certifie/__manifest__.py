{
    'name': "Fin de vie des équipements",
    'version': '18.0.1.0.0',
    'summary': "Effacement certifié des disques des équipements informatiques en fin de vie",
    'category': 'Services',
    'author': 'TechMaroc',
    'license': 'LGPL-3',
    'depends': ['contacts', 'sale_management'],
    # L'ordre compte : la sécurité d'abord, les menus en dernier.
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/data.xml',
        'report/certificat.xml',
        'views/support_views.xml',
        'views/demande_views.xml',
        'views/menus.xml',
    ],
    'demo': ['demo/demo.xml'],
    'installable': True,
    'application': True,
}
