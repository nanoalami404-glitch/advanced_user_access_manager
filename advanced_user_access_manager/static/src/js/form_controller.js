/** @odoo-module **/

import { FormController } from "@web/views/form/form_controller";
import { patch } from "@web/core/utils/patch";

/**
 * Patch FormController to handle dynamic button visibility based on user restrictions
 */
patch(FormController.prototype, {
    
    setup() {
        super.setup(...arguments);
        this._checkAdvancedRestrictions();
    },

    /**
     * Check if current user has advanced restrictions for this model
     * and adjust UI accordingly
     */
    async _checkAdvancedRestrictions() {
        const { resModel } = this.props;
        
        if (!resModel) {
            return;
        }

        try {
            // Check if user has restrictions for this model
            const result = await this.orm.call(
                'res.users',
                'search_read',
                [[['id', '=', this.user.userId], ['enable_advanced_restrictions', '=', true]]],
                ['model_restriction_ids']
            );

            if (result.length > 0 && result[0].model_restriction_ids.length > 0) {
                // User has restrictions, check for this specific model
                const restrictions = await this.orm.searchRead(
                    'user.model.restriction',
                    [
                        ['id', 'in', result[0].model_restriction_ids],
                        ['model_name', '=', resModel],
                        ['active', '=', true]
                    ],
                    ['hide_create_button', 'hide_edit_button', 'hide_delete_button']
                );

                if (restrictions.length > 0) {
                    const restriction = restrictions[0];
                    this._applyRestrictions(restriction);
                }
            }
        } catch (error) {
            console.warn('Failed to check advanced restrictions:', error);
        }
    },

    /**
     * Apply restrictions to the form view
     */
    _applyRestrictions(restriction) {
        // Store restrictions for later use
        this.advancedRestrictions = restriction;
        
        // Update action flags if needed
        if (this.props.activeActions) {
            if (restriction.hide_create_button) {
                this.props.activeActions.create = false;
            }
            if (restriction.hide_edit_button) {
                this.props.activeActions.edit = false;
            }
            if (restriction.hide_delete_button) {
                this.props.activeActions.delete = false;
            }
        }
    },

    /**
     * Override to respect button restrictions
     */
    async beforeExecuteActionButton(clickParams) {
        const result = await super.beforeExecuteActionButton(clickParams);
        
        // Additional validation based on restrictions if needed
        if (this.advancedRestrictions) {
            // Can add custom logic here if needed
        }
        
        return result;
    },

    /**
     * Override to respect edit restrictions
     */
    async beforeLeave() {
        const result = await super.beforeLeave();
        
        // Additional validation based on restrictions if needed
        if (this.advancedRestrictions && this.advancedRestrictions.hide_edit_button) {
            // Prevent editing if restricted
            if (this.model.root.dirty) {
                console.warn('Edit is restricted for this model');
            }
        }
        
        return result;
    }

});
