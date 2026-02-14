# Architecture Documentation

## System Overview

The Advanced Universal User Access Manager is built on a **layered architecture** that integrates seamlessly with Odoo's native security framework while providing enhanced per-user control.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    Odoo Frontend (Web Client)                │
├─────────────────────────────────────────────────────────────┤
│  Form Controller Patches  │  Menu Visibility  │  View Arch  │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                    Security Layer (Override)                 │
├──────────────────┬──────────────┬──────────────────────────┤
│ ir.model.access  │   ir.rule    │      ir.ui.menu         │
│   (ACL Check)    │ (Domain Rule)│   (Menu Filter)         │
└──────────────────┴──────────────┴──────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                    Access Engine Core                        │
├─────────────────────────────────────────────────────────────┤
│  • Dynamic ACL Generation                                   │
│  • Record Rule Generation                                   │
│  • User-Group Management                                    │
│  • Cache Invalidation                                       │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                    Configuration Layer                       │
├──────────────────┬──────────────────────────────────────────┤
│   res.users      │    user.model.restriction               │
│ (Extended Model) │  (Restriction Config)                   │
└──────────────────┴──────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                    Odoo ORM & Database                       │
└─────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Configuration Layer

#### res.users (Extended)
- **Purpose**: Extend user model with restriction management
- **Key Fields**:
  - `enable_advanced_restrictions`: Boolean toggle
  - `model_restriction_ids`: One2many to restrictions
  - `restriction_count`: Computed field
  - `last_restriction_update`: Timestamp

#### user.model.restriction
- **Purpose**: Store per-user, per-model access configuration
- **Key Fields**:
  - CRUD permissions (allow_read, allow_write, allow_create, allow_delete)
  - UI controls (hide_menu, hide_create_button, etc.)
  - Domain restriction (Text field for filtering)
- **Validations**:
  - Unique constraint per user per model
  - Domain syntax validation
  - Permission logic checks

### 2. Access Engine

#### user.access.engine
- **Purpose**: Central orchestrator for access rule generation
- **Key Methods**:
  - `regenerate_user_access()`: Main entry point
  - `_generate_access_rules()`: Creates ir.model.access records
  - `_generate_record_rules()`: Creates ir.rule records
  - `_cleanup_generated_rules()`: Removes old rules
  - `check_user_model_access()`: Runtime permission check

### 3. Security Overrides

#### ir.model.access (Override)
- **Purpose**: Intercept ACL checks
- **Method**: `check(model, mode, raise_exception)`
- **Logic**:
  1. Check if superuser → Allow
  2. Check if advanced restrictions enabled → Use engine
  3. Fall back to standard Odoo security

#### ir.rule (Override)
- **Purpose**: Apply domain-based restrictions
- **Method**: `_compute_domain(model_name, mode)`
- **Logic**:
  1. Get standard domain from parent
  2. If user has restrictions, add custom domain
  3. Combine using AND logic

#### ir.ui.menu (Override)
- **Purpose**: Hide menus dynamically
- **Method**: `_visible_menu_ids(debug)`
- **Logic**:
  1. Get visible menus from parent
  2. Get models with hide_menu=True
  3. Filter out menus linked to those models

### 4. View Modification

#### base (AbstractModel Override)
- **Purpose**: Modify view architecture dynamically
- **Methods**:
  - `get_views()`: Modern Odoo 18 method
  - `fields_view_get()`: Legacy compatibility
- **Logic**:
  1. Check if user has restrictions for model
  2. Modify toolbar flags (create, edit, delete)
  3. Update view arch with attributes

## Data Flow

### Configuration Flow

```
Admin configures restriction
         ↓
user.model.restriction.create()
         ↓
Trigger validation (domain, uniqueness)
         ↓
Call user._regenerate_user_access_rules()
         ↓
Access Engine generates ACLs and rules
         ↓
Clear caches
         ↓
Changes take effect immediately
```

### Runtime Access Check Flow

```
User attempts to access model
         ↓
ir.model.access.check() called
         ↓
Is superuser? → YES → Allow
         ↓ NO
Has advanced restrictions? → NO → Standard Odoo security
         ↓ YES
access_engine.check_user_model_access()
         ↓
Check configured permissions
         ↓
Allow or Deny
```

### Domain Restriction Flow

```
User searches records
         ↓
ir.rule._compute_domain() called
         ↓
Get standard domain
         ↓
Has domain restriction? → NO → Return standard domain
         ↓ YES
Parse domain with safe context
         ↓
Combine: ['&'] + standard_domain + custom_domain
         ↓
Return combined domain
         ↓
ORM filters records automatically
```

## Security Architecture

### Multi-Layer Security

1. **Layer 1: Odoo Native Security**
   - Group-based permissions
   - Standard ACLs and rules
   - Always active as baseline

2. **Layer 2: Advanced Restrictions**
   - Per-user overrides
   - Model-specific controls
   - Domain-based filtering

3. **Layer 3: Safeguards**
   - Superuser bypass
   - Admin protection
   - Domain validation

### Permission Resolution

```python
def resolve_permission(user, model, operation):
    # Step 1: Superuser always allowed
    if user.is_superuser():
        return ALLOW
    
    # Step 2: Check advanced restrictions
    if user.enable_advanced_restrictions:
        restriction = get_restriction(user, model)
        if restriction:
            return restriction.get_permission(operation)
    
    # Step 3: Fall back to standard Odoo
    return check_standard_odoo_security(user, model, operation)
```

## Performance Optimization

### Caching Strategy

1. **ORM Cache**: Leverages Odoo's built-in record cache
2. **Method Cache**: Uses `@api.model` for stateless methods
3. **Access Cache**: Odoo automatically caches `ir.model.access` checks
4. **Rule Cache**: `ir.rule` domains are cached per model

### Query Optimization

- **Indexed Fields**: `user_id`, `model_id`, `model_name`
- **Efficient Searches**: Uses domain filters instead of loops
- **Batch Operations**: Regenerates all user rules in one transaction

### Memory Management

- **Lazy Loading**: Rules generated only when needed
- **Cleanup**: Old rules deleted before generating new ones
- **Limited Scope**: Only affects configured users/models

## Scalability Considerations

### Horizontal Scaling

- **Stateless Design**: No server-side session state
- **Database-Driven**: All config in PostgreSQL
- **Cache Invalidation**: Automatic across instances

### Vertical Scaling

- **Optimized Queries**: Minimal database overhead
- **Efficient Indexing**: Fast lookups
- **Resource Usage**: Negligible CPU/memory impact

### Limits and Recommendations

| Metric | Soft Limit | Hard Limit | Recommendation |
|--------|------------|------------|----------------|
| Restrictions per user | 50 | 500 | Keep focused |
| Users with restrictions | 1000 | Unlimited | Monitor performance |
| Domain complexity | Simple | Complex | Test thoroughly |
| Rule regeneration time | <1s | <10s | Optimize domains |

## Extension Points

### Custom Hooks

Developers can extend the module by:

1. **Override Access Engine Methods**:
```python
class CustomAccessEngine(models.Model):
    _inherit = 'user.access.engine'
    
    def _generate_access_rules(self, user):
        # Custom logic
        return super()._generate_access_rules(user)
```

2. **Add Custom Validations**:
```python
class CustomRestriction(models.Model):
    _inherit = 'user.model.restriction'
    
    @api.constrains('domain_restriction')
    def _check_custom_domain(self):
        # Custom validation
        pass
```

3. **Extend UI**:
```xml
<record id="view_custom_restriction_form" model="ir.ui.view">
    <field name="name">custom.restriction.form</field>
    <field name="model">user.model.restriction</field>
    <field name="inherit_id" ref="advanced_user_access_manager.view_user_model_restriction_form"/>
    <field name="arch" type="xml">
        <!-- Custom fields -->
    </field>
</record>
```

## Testing Strategy

### Unit Tests
- Restriction creation and validation
- Domain parsing and evaluation
- Permission resolution logic

### Integration Tests
- End-to-end access control
- Menu visibility
- Button hiding
- Multi-company scenarios

### Performance Tests
- Bulk restriction generation
- Large dataset filtering
- Concurrent user access

## Migration and Upgrades

### Database Schema
- All tables use standard Odoo patterns
- No custom SQL required
- Automatic migration via Odoo framework

### Backward Compatibility
- Module can be uninstalled cleanly
- No data corruption on removal
- Standard Odoo security remains intact

---

**Last Updated**: 2024  
**Version**: 18.0.1.0.0
