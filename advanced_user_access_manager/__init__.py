# -*- coding: utf-8 -*-

from . import models

def post_init_hook(env):
    """
    Post-installation hook to initialize the access management system.
    This ensures that the module is ready to use immediately after installation.
    """
    # Clear any cached access rights to ensure clean state
    env['ir.model.access'].clear_caches()
    env['ir.rule'].clear_caches()
    
    # Initialize access engine
    access_engine = env['user.access.engine']
    access_engine._initialize_system()
