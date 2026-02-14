# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.osv import expression
import logging
import json

_logger = logging.getLogger(__name__)


class UserModelRestriction(models.Model):
    _name = 'user.model.restriction'
    _description = 'User Model Access Restriction'
    _order = 'user_id, model_id'
    _rec_name = 'display_name'

    user_id = fields.Many2one(
        comodel_name='res.users',
        string='User',
        required=True,
        ondelete='cascade',
        index=True,
        help='User to whom this restriction applies'
    )
    
    model_id = fields.Many2one(
        comodel_name='ir.model',
        string='Model',
        required=True,
        ondelete='cascade',
        index=True,
        domain=[('transient', '=', False)],
        help='Model to which this restriction applies'
    )
    
    model_name = fields.Char(
        related='model_id.model',
        string='Model Technical Name',
        store=True,
        index=True
    )
    
    display_name = fields.Char(
        string='Display Name',
        compute='_compute_display_name',
        store=True
    )
    
    # CRUD Permissions
    allow_read = fields.Boolean(
        string='Allow Read',
        default=False,
        help='Allow user to read/view records of this model'
    )
    
    allow_write = fields.Boolean(
        string='Allow Write',
        default=False,
        help='Allow user to edit/modify records of this model'
    )
    
    allow_create = fields.Boolean(
        string='Allow Create',
        default=False,
        help='Allow user to create new records of this model'
    )
    
    allow_delete = fields.Boolean(
        string='Allow Delete',
        default=False,
        help='Allow user to delete records of this model'
    )
    
    # UI Permissions
    hide_menu = fields.Boolean(
        string='Hide Menu',
        default=False,
        help='Hide menu items associated with this model from the user'
    )
    
    hide_create_button = fields.Boolean(
        string='Hide Create Button',
        default=False,
        help='Hide the Create button in views for this model'
    )
    
    hide_edit_button = fields.Boolean(
        string='Hide Edit Button',
        default=False,
        help='Hide the Edit button in form views for this model'
    )
    
    hide_delete_button = fields.Boolean(
        string='Hide Delete Button',
        default=False,
        help='Hide the Delete button in views for this model'
    )
    
    # Domain Restriction
    domain_restriction = fields.Text(
        string='Domain Filter',
        help='Optional domain to filter which records the user can access. '
             'Example: [("state", "=", "draft")] or [("user_id", "=", user.id)]'
    )
    
    domain_valid = fields.Boolean(
        string='Domain Valid',
        compute='_compute_domain_valid',
        store=True
    )
    
    # Metadata
    active = fields.Boolean(
        string='Active',
        default=True,
        help='Uncheck to temporarily disable this restriction without deleting it'
    )
    
    notes = fields.Text(
        string='Notes',
        help='Internal notes about this restriction'
    )
    
    # Computed fields for UI
    permission_summary = fields.Char(
        string='Permissions',
        compute='_compute_permission_summary'
    )

    @api.depends('user_id', 'model_id')
    def _compute_display_name(self):
        """Compute a human-readable display name."""
        for record in self:
            if record.user_id and record.model_id:
                record.display_name = f'{record.user_id.name} - {record.model_id.name}'
            else:
                record.display_name = 'New Restriction'

    @api.depends('allow_read', 'allow_write', 'allow_create', 'allow_delete')
    def _compute_permission_summary(self):
        """Compute a summary of enabled permissions."""
        for record in self:
            perms = []
            if record.allow_read:
                perms.append('Read')
            if record.allow_write:
                perms.append('Write')
            if record.allow_create:
                perms.append('Create')
            if record.allow_delete:
                perms.append('Delete')
            
            record.permission_summary = ', '.join(perms) if perms else 'No Permissions'

    @api.depends('domain_restriction')
    def _compute_domain_valid(self):
        """Validate the domain syntax."""
        for record in self:
            record.domain_valid = record._validate_domain(record.domain_restriction)

    def _validate_domain(self, domain_str):
        """
        Validate that a domain string is properly formatted.
        
        Args:
            domain_str: String representation of a domain
            
        Returns:
            bool: True if valid, False otherwise
        """
        if not domain_str or not domain_str.strip():
            return True  # Empty domain is valid
        
        try:
            # Try to parse as Python literal
            domain = eval(domain_str, {'__builtins__': {}}, {})
            
            # Validate it's a list
            if not isinstance(domain, list):
                return False
            
            # Basic domain structure validation
            for item in domain:
                if isinstance(item, tuple) and len(item) >= 3:
                    continue
                elif isinstance(item, str) and item in ('&', '|', '!'):
                    continue
                else:
                    return False
            
            return True
            
        except Exception as e:
            _logger.warning(f'Invalid domain syntax: {domain_str}. Error: {str(e)}')
            return False

    @api.constrains('domain_restriction')
    def _check_domain_restriction(self):
        """Ensure domain restriction is valid if provided."""
        for record in self:
            if record.domain_restriction and not record._validate_domain(record.domain_restriction):
                raise ValidationError(
                    _('Invalid domain syntax for model %s. '
                      'Domain must be a valid Python list expression. '
                      'Example: [("field", "=", "value")]') % record.model_id.name
                )

    @api.constrains('user_id', 'model_id')
    def _check_unique_restriction(self):
        """Ensure only one restriction per user per model."""
        for record in self:
            existing = self.search([
                ('user_id', '=', record.user_id.id),
                ('model_id', '=', record.model_id.id),
                ('id', '!=', record.id),
                ('active', '=', True)
            ])
            
            if existing:
                raise ValidationError(
                    _('A restriction for user %s and model %s already exists. '
                      'Please edit the existing restriction instead.') % 
                    (record.user_id.name, record.model_id.name)
                )

    @api.constrains('allow_write', 'allow_create', 'allow_delete', 'allow_read')
    def _check_permission_logic(self):
        """Validate logical permission dependencies."""
        for record in self:
            # Write, create, and delete require read
            if (record.allow_write or record.allow_create or record.allow_delete) and not record.allow_read:
                _logger.warning(
                    f'Restriction for {record.model_id.name}: Write/Create/Delete permissions '
                    f'typically require Read permission. Current config may not work as expected.'
                )

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to trigger access rule generation."""
        records = super(UserModelRestriction, self).create(vals_list)
        
        # Trigger access regeneration for affected users
        users = records.mapped('user_id').filtered('enable_advanced_restrictions')
        for user in users:
            user._regenerate_user_access_rules()
        
        return records

    def write(self, vals):
        """Override write to trigger access rule regeneration."""
        result = super(UserModelRestriction, self).write(vals)
        
        # Trigger access regeneration for affected users
        users = self.mapped('user_id').filtered('enable_advanced_restrictions')
        for user in users:
            user._regenerate_user_access_rules()
        
        return result

    def unlink(self):
        """Override unlink to clean up generated access rules."""
        # Store affected users before deletion
        users = self.mapped('user_id')
        
        result = super(UserModelRestriction, self).unlink()
        
        # Trigger access regeneration for affected users
        for user in users.filtered('enable_advanced_restrictions'):
            user._regenerate_user_access_rules()
        
        return result

    def action_test_domain(self):
        """Action to test the domain restriction."""
        self.ensure_one()
        
        if not self.domain_restriction:
            raise ValidationError(_('No domain configured to test.'))
        
        if not self.domain_valid:
            raise ValidationError(_('Cannot test invalid domain.'))
        
        try:
            # Parse domain
            domain = eval(self.domain_restriction, {'__builtins__': {}}, {})
            
            # Try to search with the domain
            model = self.env[self.model_name]
            count = model.search_count(domain)
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Domain Test Successful'),
                    'message': _('Domain is valid. Found %d records matching the filter.') % count,
                    'type': 'success',
                    'sticky': False,
                }
            }
            
        except Exception as e:
            raise ValidationError(_('Domain test failed: %s') % str(e))

    def get_parsed_domain(self):
        """
        Get the parsed domain with dynamic variables resolved.
        
        Returns:
            list: Parsed domain ready for use in search/rules
        """
        self.ensure_one()
        
        if not self.domain_restriction:
            return []
        
        try:
            # Create safe evaluation context with user reference
            safe_context = {
                '__builtins__': {},
                'user': self.user_id,
                'uid': self.user_id.id,
                'company': self.user_id.company_id,
                'company_id': self.user_id.company_id.id,
            }
            
            domain = eval(self.domain_restriction, safe_context, {})
            return domain if isinstance(domain, list) else []
            
        except Exception as e:
            _logger.error(f'Failed to parse domain for restriction {self.id}: {str(e)}')
            return []
