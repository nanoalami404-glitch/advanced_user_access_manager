# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    enable_advanced_restrictions = fields.Boolean(
        string='Enable Advanced Access Restrictions',
        default=False,
        help='Enable custom per-model access restrictions for this user. '
             'When enabled, the configured restrictions will override default group permissions.'
    )
    
    model_restriction_ids = fields.One2many(
        comodel_name='user.model.restriction',
        inverse_name='user_id',
        string='Model Access Restrictions',
        help='Configure granular access control for specific models'
    )
    
    restriction_count = fields.Integer(
        string='Active Restrictions',
        compute='_compute_restriction_count',
        store=True
    )
    
    last_restriction_update = fields.Datetime(
        string='Last Restriction Update',
        readonly=True,
        help='Timestamp of the last access restriction modification'
    )

    @api.depends('model_restriction_ids')
    def _compute_restriction_count(self):
        """Compute the number of active restrictions for each user."""
        for user in self:
            user.restriction_count = len(user.model_restriction_ids)

    @api.constrains('enable_advanced_restrictions', 'model_restriction_ids')
    def _check_restrictions_consistency(self):
        """Validate that restrictions are properly configured."""
        for user in self:
            if user.enable_advanced_restrictions and not user.model_restriction_ids:
                _logger.warning(
                    f'User {user.name} (ID: {user.id}) has advanced restrictions enabled '
                    f'but no restrictions configured. This may lead to unexpected behavior.'
                )

    def write(self, vals):
        """Override write to trigger access rule regeneration when restrictions change."""
        # Track if we need to regenerate access rules
        regenerate_access = False
        
        if 'enable_advanced_restrictions' in vals or 'model_restriction_ids' in vals:
            regenerate_access = True
            vals['last_restriction_update'] = fields.Datetime.now()
        
        result = super(ResUsers, self).write(vals)
        
        if regenerate_access:
            # Trigger access rule regeneration for affected users
            self._regenerate_user_access_rules()
        
        return result

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to handle initial restriction setup."""
        users = super(ResUsers, self).create(vals_list)
        
        # Initialize access rules for new users if they have restrictions
        users_with_restrictions = users.filtered('enable_advanced_restrictions')
        if users_with_restrictions:
            users_with_restrictions._regenerate_user_access_rules()
        
        return users

    def _regenerate_user_access_rules(self):
        """Trigger regeneration of access rules for this user."""
        self.ensure_one()
        
        # Skip for superuser
        if self.id == self.env.ref('base.user_admin').id:
            _logger.info('Skipping access rule regeneration for superuser')
            return
        
        # Skip for system users
        if self._is_system():
            _logger.info(f'Skipping access rule regeneration for system user: {self.name}')
            return
        
        # Delegate to access engine
        access_engine = self.env['user.access.engine']
        access_engine.regenerate_user_access(self)
        
        # Clear caches to ensure changes take effect immediately
        self.env['ir.model.access'].clear_caches()
        self.env['ir.rule'].clear_caches()
        self.clear_caches()
        
        _logger.info(f'Successfully regenerated access rules for user: {self.name} (ID: {self.id})')

    def action_reset_restrictions(self):
        """Action to reset all restrictions for the user."""
        self.ensure_one()
        
        if self.id == self.env.ref('base.user_admin').id:
            raise UserError(_('Cannot reset restrictions for the administrator user.'))
        
        # Archive or delete existing restrictions
        self.model_restriction_ids.unlink()
        
        # Disable advanced restrictions
        self.enable_advanced_restrictions = False
        
        # Clean up generated access rules and ACLs
        access_engine = self.env['user.access.engine']
        access_engine.cleanup_user_access(self)
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('All access restrictions have been reset for user: %s') % self.name,
                'type': 'success',
                'sticky': False,
            }
        }

    def action_apply_restrictions(self):
        """Action to apply/refresh access restrictions."""
        self.ensure_one()
        
        if not self.enable_advanced_restrictions:
            raise UserError(_('Advanced restrictions are not enabled for this user.'))
        
        if not self.model_restriction_ids:
            raise UserError(_('No model restrictions configured. Please add at least one restriction.'))
        
        # Regenerate access rules
        self._regenerate_user_access_rules()
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Access restrictions have been applied for user: %s') % self.name,
                'type': 'success',
                'sticky': False,
            }
        }

    def action_view_restrictions(self):
        """Open a view showing all restrictions for this user."""
        self.ensure_one()
        
        return {
            'name': _('Access Restrictions for %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'user.model.restriction',
            'view_mode': 'list,form',
            'domain': [('user_id', '=', self.id)],
            'context': {'default_user_id': self.id},
            'target': 'current',
        }

    @api.model
    def _is_admin(self):
        """Check if current user is administrator."""
        return self.env.user.id == self.env.ref('base.user_admin').id

    @api.model
    def _is_system(self):
        """Check if user is a system user."""
        return self.share is False and self._is_internal()

    def _has_advanced_restriction_for_model(self, model_name):
        """Check if user has advanced restrictions for a specific model."""
        self.ensure_one()
        
        if not self.enable_advanced_restrictions:
            return False
        
        model = self.env['ir.model'].search([('model', '=', model_name)], limit=1)
        if not model:
            return False
        
        return bool(self.model_restriction_ids.filtered(lambda r: r.model_id.id == model.id))

    def _get_restriction_for_model(self, model_name):
        """Get the restriction record for a specific model."""
        self.ensure_one()
        
        if not self.enable_advanced_restrictions:
            return self.env['user.model.restriction']
        
        model = self.env['ir.model'].search([('model', '=', model_name)], limit=1)
        if not model:
            return self.env['user.model.restriction']
        
        return self.model_restriction_ids.filtered(lambda r: r.model_id.id == model.id)
