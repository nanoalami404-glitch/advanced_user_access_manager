# -*- coding: utf-8 -*-
{
    'name': 'Advanced Universal User Access Manager',
    'version': '18.0.1.0.0',
    'category': 'Administration',
    'summary': 'Dynamic per-user access control system for all Odoo models',
    'description': """
        Advanced Universal User Access Manager
        ========================================
        
        Enterprise-grade dynamic access control system that allows administrators
        to configure granular per-user permissions for ANY model in Odoo.
        
        Key Features:
        -------------
        * Universal model support - works with ALL installed models
        * Per-user, per-model CRUD permissions
        * Dynamic menu hiding based on model access
        * Dynamic button control (create/edit/delete)
        * Domain-based record restrictions
        * Automatic rule generation and updates
        * Performance-optimized with intelligent caching
        * Multi-company compatible
        * No core modifications required
        * Production-ready and secure
        
        Technical Highlights:
        --------------------
        * Model-agnostic architecture
        * Dynamic view inheritance
        * Automated ACL and rule management
        * Safe domain validation
        * Admin and superuser protection
        * Audit trail support
        * Memory-efficient caching
        
        Perfect for:
        -----------
        * SaaS environments with multiple user types
        * Organizations requiring fine-grained access control
        * Multi-tenant systems
        * Compliance-driven businesses
        * Enterprise deployments
    """,
    'author': 'Alan',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'web',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/default_data.xml',
        'views/res_users_view.xml',
        'views/user_model_restriction_view.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'advanced_user_access_manager/static/src/js/form_controller.js',
        ],
    },
    'images': ['static/description/banner.png'],
    # 'live_test_url': 'https://your-demo-url.com',
    # 'price': 49.00,
    # 'currency': 'EUR',
    'installable': True,
    'application': True,
    'auto_install': False,
    'post_init_hook': 'post_init_hook',
}
