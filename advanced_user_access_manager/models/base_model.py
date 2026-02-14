# -*- coding: utf-8 -*-

from odoo import models, api
import logging

_logger = logging.getLogger(__name__)


class BaseModel(models.AbstractModel):
    _inherit = 'base'

    @api.model
    def get_views(self, views, options=None):
        """
        Override to dynamically modify views based on user restrictions.
        
        This allows us to hide create/edit/delete buttons for specific users
        on specific models.
        """
        result = super(BaseModel, self).get_views(views, options)
        
        # Get current user
        user = self.env.user
        
        # Skip for superuser
        if user._is_superuser():
            return result
        
        # Check if user has advanced restrictions
        if not hasattr(user, 'enable_advanced_restrictions') or not user.enable_advanced_restrictions:
            return result
        
        # Get restriction for this model
        model_name = self._name
        restriction = user._get_restriction_for_model(model_name)
        
        if not restriction:
            return result
        
        # Modify view flags based on restrictions
        for view_type, view_data in result.get('views', {}).items():
            if not isinstance(view_data, dict):
                continue
            
            # Get or create toolbar settings
            if 'toolbar' not in view_data:
                view_data['toolbar'] = {}
            
            # Modify form view
            if view_type == 'form':
                # Hide edit button
                if restriction.hide_edit_button:
                    view_data['toolbar']['edit'] = False
                
                # Hide delete button
                if restriction.hide_delete_button:
                    view_data['toolbar']['delete'] = False
            
            # Modify list/tree view
            if view_type in ('list', 'tree'):
                # Hide create button
                if restriction.hide_create_button:
                    view_data['toolbar']['create'] = False
                
                # Hide delete button
                if restriction.hide_delete_button:
                    view_data['toolbar']['delete'] = False
        
        # Also modify the main view models info
        if 'models' in result:
            model_info = result['models'].get(model_name, {})
            
            # Set permissions based on restrictions
            if restriction.hide_create_button or not restriction.allow_create:
                model_info['create'] = False
            
            if restriction.hide_edit_button or not restriction.allow_write:
                model_info['edit'] = False
            
            if restriction.hide_delete_button or not restriction.allow_delete:
                model_info['unlink'] = False
        
        return result

    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        """
        Legacy method override for backwards compatibility.
        
        Modifies view architecture to hide buttons based on user restrictions.
        """
        result = super(BaseModel, self).fields_view_get(view_id, view_type, toolbar, submenu)
        
        # Get current user
        user = self.env.user
        
        # Skip for superuser
        if user._is_superuser():
            return result
        
        # Check if user has advanced restrictions
        if not hasattr(user, 'enable_advanced_restrictions') or not user.enable_advanced_restrictions:
            return result
        
        # Get restriction for this model
        model_name = self._name
        restriction = user._get_restriction_for_model(model_name)
        
        if not restriction:
            return result
        
        # Modify arch to add button restrictions
        from lxml import etree
        
        arch = etree.fromstring(result['arch'])
        
        # Add create="false" attribute to tree/list views
        if view_type in ('tree', 'list') and restriction.hide_create_button:
            arch.set('create', 'false')
        
        # Add edit="false" attribute to tree/list views
        if view_type in ('tree', 'list') and restriction.hide_edit_button:
            arch.set('edit', 'false')
        
        # Add delete="false" attribute to tree/list/form views
        if restriction.hide_delete_button:
            arch.set('delete', 'false')
        
        # Update arch in result
        result['arch'] = etree.tostring(arch, encoding='unicode')
        
        return result
