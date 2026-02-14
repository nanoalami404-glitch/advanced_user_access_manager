# -*- coding: utf-8 -*-

from odoo import models, api
import logging

_logger = logging.getLogger(__name__)


class IrRule(models.Model):
    _inherit = 'ir.rule'

    @api.model
    def _compute_domain(self, model_name, mode="read"):
        """
        Override to ensure advanced access rules are properly applied.
        
        This integrates our dynamic domain restrictions with Odoo's rule system.
        """
        # Get the standard domain from parent
        domain = super(IrRule, self)._compute_domain(model_name, mode)
        
        # Get current user
        user = self.env.user
        
        # Skip for superuser
        if user._is_superuser():
            return domain
        
        # Check if user has advanced restrictions
        if hasattr(user, 'enable_advanced_restrictions') and user.enable_advanced_restrictions:
            restriction = user._get_restriction_for_model(model_name)
            
            if restriction and restriction.domain_restriction:
                # Add the advanced access domain to the computed domain
                advanced_domain = restriction.get_parsed_domain()
                
                if advanced_domain:
                    _logger.debug(f'Applying advanced domain for user {user.name} on model {model_name}')
                    # Combine domains using AND logic
                    if domain:
                        domain = ['&'] + domain + advanced_domain
                    else:
                        domain = advanced_domain
        
        return domain
