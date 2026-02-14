# -*- coding: utf-8 -*-

from odoo import models, api
import logging

_logger = logging.getLogger(__name__)


class IrModelAccess(models.Model):
    _inherit = 'ir.model.access'

    @api.model
    def check(self, model, mode='read', raise_exception=True):
        """
        Override to integrate advanced user access restrictions.
        
        This method is called by Odoo to check if the current user has
        permission to perform an operation on a model.
        """
        # Get current user
        user = self.env.user
        
        # Always allow superuser
        if user._is_superuser():
            return True
        
        # Check if user has advanced restrictions enabled
        if hasattr(user, 'enable_advanced_restrictions') and user.enable_advanced_restrictions:
            # Check if there's a specific restriction for this model
            if user._has_advanced_restriction_for_model(model):
                access_engine = self.env['user.access.engine']
                has_access = access_engine.check_user_model_access(user, model, mode)
                
                if not has_access and raise_exception:
                    from odoo.exceptions import AccessError
                    raise AccessError(
                        f'You do not have permission to {mode} records of model {model}. '
                        f'Contact your administrator if you believe this is incorrect.'
                    )
                
                return has_access
        
        # Fall back to standard Odoo access control
        return super(IrModelAccess, self).check(model, mode, raise_exception)
