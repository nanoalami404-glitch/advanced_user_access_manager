# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class UserAccessEngine(models.Model):
    _name = 'user.access.engine'
    _description = 'User Access Engine - Dynamic ACL and Rule Generator'

    @api.model
    def _initialize_system(self):
        """Initialize the access management system."""
        _logger.info('Initializing Advanced User Access Manager system...')
        
        # Clear any stale cached data
        self.env['ir.model.access'].clear_caches()
        self.env['ir.rule'].clear_caches()
        
        _logger.info('Advanced User Access Manager system initialized successfully')

    @api.model
    def regenerate_user_access(self, user):
        """
        Regenerate all access rules for a specific user.
        
        Args:
            user: res.users record
        """
        if not user or not user.enable_advanced_restrictions:
            return
        
        # Skip superuser and admin
        if user.id == self.env.ref('base.user_admin').id:
            _logger.info('Skipping access regeneration for admin user')
            return
        
        _logger.info(f'Regenerating access rules for user: {user.name} (ID: {user.id})')
        
        # Clean up old generated rules
        self._cleanup_generated_rules(user)
        
        # Generate new rules based on restrictions
        if user.model_restriction_ids:
            self._generate_access_rules(user)
            self._generate_record_rules(user)
        
        # Clear caches
        self.env['ir.model.access'].clear_caches()
        self.env['ir.rule'].clear_caches()
        
        _logger.info(f'Access rules regenerated for user: {user.name}')

    @api.model
    def _cleanup_generated_rules(self, user):
        """
        Clean up all auto-generated access rules for a user.
        
        Args:
            user: res.users record
        """
        # Remove generated record rules
        rule_prefix = f'advanced_access_user_{user.id}_'
        rules = self.env['ir.rule'].sudo().search([
            ('name', 'like', rule_prefix)
        ])
        
        if rules:
            _logger.info(f'Removing {len(rules)} generated record rules for user {user.id}')
            rules.unlink()
        
        # Remove generated model access rights
        access_prefix = f'access_advanced_user_{user.id}_'
        accesses = self.env['ir.model.access'].sudo().search([
            ('name', 'like', access_prefix)
        ])
        
        if accesses:
            _logger.info(f'Removing {len(accesses)} generated access rights for user {user.id}')
            accesses.unlink()

    @api.model
    def _generate_access_rules(self, user):
        """
        Generate ir.model.access records for user restrictions.
        
        Args:
            user: res.users record
        """
        access_obj = self.env['ir.model.access'].sudo()
        
        for restriction in user.model_restriction_ids.filtered('active'):
            # Create unique name for this access rule
            access_name = f'access_advanced_user_{user.id}_{restriction.model_id.model.replace(".", "_")}'
            
            # Check if already exists
            existing = access_obj.search([('name', '=', access_name)], limit=1)
            
            vals = {
                'name': access_name,
                'model_id': restriction.model_id.id,
                'perm_read': restriction.allow_read,
                'perm_write': restriction.allow_write,
                'perm_create': restriction.allow_create,
                'perm_unlink': restriction.allow_delete,
            }
            
            if existing:
                existing.write(vals)
                _logger.debug(f'Updated access rule: {access_name}')
            else:
                access_obj.create(vals)
                _logger.debug(f'Created access rule: {access_name}')

    @api.model
    def _generate_record_rules(self, user):
        """
        Generate ir.rule records for domain-based restrictions.
        
        Args:
            user: res.users record
        """
        rule_obj = self.env['ir.rule'].sudo()
        
        for restriction in user.model_restriction_ids.filtered(lambda r: r.active and r.domain_restriction):
            # Get parsed domain
            domain = restriction.get_parsed_domain()
            
            if not domain:
                _logger.warning(f'Skipping rule generation for restriction {restriction.id} - invalid domain')
                continue
            
            # Create unique name for this rule
            rule_name = f'advanced_access_user_{user.id}_{restriction.model_id.model.replace(".", "_")}_domain'
            
            # Check if already exists
            existing = rule_obj.search([('name', '=', rule_name)], limit=1)
            
            # Convert domain to string for storage
            domain_str = str(domain)
            
            vals = {
                'name': rule_name,
                'model_id': restriction.model_id.id,
                'domain_force': domain_str,
                'groups': [],  # Apply to specific users, not groups
                'perm_read': restriction.allow_read,
                'perm_write': restriction.allow_write,
                'perm_create': restriction.allow_create,
                'perm_unlink': restriction.allow_delete,
            }
            
            if existing:
                existing.write(vals)
                _logger.debug(f'Updated record rule: {rule_name}')
            else:
                rule = rule_obj.create(vals)
                # Link rule to specific user
                self._link_rule_to_user(rule, user)
                _logger.debug(f'Created record rule: {rule_name}')

    @api.model
    def _link_rule_to_user(self, rule, user):
        """
        Link a record rule to a specific user.
        This is done by creating a user-specific group if needed.
        
        Args:
            rule: ir.rule record
            user: res.users record
        """
        # Create or get user-specific group
        group_name = f'Advanced Access User {user.id}'
        group_xml_id = f'advanced_user_access_manager.group_advanced_user_{user.id}'
        
        group = self.env['res.groups'].sudo().search([
            ('name', '=', group_name)
        ], limit=1)
        
        if not group:
            group = self.env['res.groups'].sudo().create({
                'name': group_name,
                'comment': f'Auto-generated group for advanced access control - User: {user.name}',
                'users': [(6, 0, [user.id])],
            })
        else:
            # Ensure user is in the group
            if user.id not in group.users.ids:
                group.write({'users': [(4, user.id)]})
        
        # Link rule to group
        rule.write({'groups': [(6, 0, [group.id])]})

    @api.model
    def cleanup_user_access(self, user):
        """
        Complete cleanup of all generated access controls for a user.
        
        Args:
            user: res.users record
        """
        _logger.info(f'Cleaning up access controls for user: {user.name} (ID: {user.id})')
        
        # Clean up generated rules
        self._cleanup_generated_rules(user)
        
        # Clean up user-specific group
        group_name = f'Advanced Access User {user.id}'
        group = self.env['res.groups'].sudo().search([
            ('name', '=', group_name)
        ], limit=1)
        
        if group:
            group.unlink()
            _logger.info(f'Removed user-specific group: {group_name}')
        
        # Clear caches
        self.env['ir.model.access'].clear_caches()
        self.env['ir.rule'].clear_caches()

    @api.model
    def regenerate_all_user_access(self):
        """Regenerate access rules for all users with advanced restrictions."""
        users = self.env['res.users'].search([
            ('enable_advanced_restrictions', '=', True),
            ('id', '!=', self.env.ref('base.user_admin').id)
        ])
        
        _logger.info(f'Regenerating access rules for {len(users)} users')
        
        for user in users:
            try:
                self.regenerate_user_access(user)
            except Exception as e:
                _logger.error(f'Failed to regenerate access for user {user.name}: {str(e)}')
        
        _logger.info('Bulk access regeneration completed')

    @api.model
    def check_user_model_access(self, user, model_name, operation='read'):
        """
        Check if a user has access to perform an operation on a model.
        
        Args:
            user: res.users record
            model_name: string, technical model name
            operation: string, one of 'read', 'write', 'create', 'unlink'
            
        Returns:
            bool: True if access granted, False otherwise
        """
        # Admin always has access
        if user.id == self.env.ref('base.user_admin').id:
            return True
        
        # If advanced restrictions not enabled, use default Odoo behavior
        if not user.enable_advanced_restrictions:
            return True
        
        # Get restriction for this model
        restriction = user._get_restriction_for_model(model_name)
        
        if not restriction:
            # No specific restriction, use default Odoo behavior
            return True
        
        # Check permission based on operation
        permission_map = {
            'read': restriction.allow_read,
            'write': restriction.allow_write,
            'create': restriction.allow_create,
            'unlink': restriction.allow_delete,
        }
        
        return permission_map.get(operation, False)
