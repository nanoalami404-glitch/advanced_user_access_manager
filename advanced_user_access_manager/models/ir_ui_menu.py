# -*- coding: utf-8 -*-

from odoo import models, api
import logging

_logger = logging.getLogger(__name__)


class IrUiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    @api.model
    @api.returns('self')
    def _visible_menu_ids(self, debug=False):
        """
        Override to hide menus based on advanced access restrictions.
        
        This method filters out menus that the user shouldn't see based on
        their model access restrictions.
        """
        # Get visible menus from parent implementation
        visible = super(IrUiMenu, self)._visible_menu_ids(debug)
        
        # Get current user
        user = self.env.user
        
        # Skip for superuser
        if user._is_superuser():
            return visible
        
        # Check if user has advanced restrictions enabled
        if not hasattr(user, 'enable_advanced_restrictions') or not user.enable_advanced_restrictions:
            return visible
        
        # Get all restrictions with hide_menu enabled
        restrictions = user.model_restriction_ids.filtered(lambda r: r.active and r.hide_menu)
        
        if not restrictions:
            return visible
        
        # Get models to hide
        hidden_models = restrictions.mapped('model_name')
        
        # Filter out menus linked to hidden models
        menus_to_hide = self.env['ir.ui.menu']
        
        for menu in visible:
            # Check if menu has an action
            if menu.action:
                action = menu.action
                
                # Get the model associated with this action
                model_name = None
                
                if hasattr(action, 'res_model'):
                    model_name = action.res_model
                elif hasattr(action, 'model'):
                    model_name = action.model
                
                # Hide menu if model is in restricted list
                if model_name and model_name in hidden_models:
                    menus_to_hide |= menu
                    _logger.debug(f'Hiding menu {menu.name} for user {user.name} (model: {model_name})')
        
        # Return visible menus minus hidden ones
        return visible - menus_to_hide

    @api.model
    def load_menus(self, debug=False):
        """
        Override to apply menu visibility filtering.
        """
        result = super(IrUiMenu, self).load_menus(debug)
        
        # Additional filtering is handled by _visible_menu_ids
        # This ensures consistency across different menu loading methods
        
        return result
