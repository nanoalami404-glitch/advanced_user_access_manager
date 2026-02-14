# Security Documentation

## Security Model

The Advanced Universal User Access Manager implements a **defense-in-depth** security model that works **with** Odoo's native security, not against it.

## Security Principles

### 1. Least Privilege
- Users start with no access unless explicitly granted
- Permissions must be explicitly configured
- Default deny policy for unconfigured models

### 2. Separation of Duties
- Only system administrators can configure restrictions
- Users cannot modify their own restrictions
- Audit trail for all changes

### 3. Defense in Depth
- Multiple layers of security checks
- Fallback to Odoo native security
- Safeguards against misconfiguration

### 4. Fail-Safe Defaults
- Superuser always has access
- Admin users cannot be restricted
- Invalid configuration defaults to deny

## Security Architecture

### Access Control Layers

```
┌─────────────────────────────────────────┐
│  Layer 1: Superuser & Admin Protection  │  ← Always ALLOW
├─────────────────────────────────────────┤
│  Layer 2: Advanced User Restrictions    │  ← Per-user rules
├─────────────────────────────────────────┤
│  Layer 3: Standard Odoo Security        │  ← Group-based ACLs
├─────────────────────────────────────────┤
│  Layer 4: Database-Level Permissions    │  ← PostgreSQL RLS
└─────────────────────────────────────────┘
```

### Permission Resolution Flow

```python
def check_access(user, model, operation):
    # Layer 1: Superuser bypass
    if user.id == SUPERUSER_ID:
        return ALLOW
    
    # Layer 2: Advanced restrictions
    if user.enable_advanced_restrictions:
        restriction = get_restriction(user, model)
        if restriction:
            # Explicit permission check
            permission = restriction.get_permission(operation)
            if not permission:
                raise AccessError("Access Denied by Advanced Restrictions")
            
            # Apply domain filtering
            if restriction.domain_restriction:
                apply_domain_filter(restriction.domain)
            
            return ALLOW
    
    # Layer 3: Standard Odoo security
    return check_odoo_groups(user, model, operation)
```

## Protected Components

### 1. Administrator Protection

**Implementation**:
```python
def _regenerate_user_access_rules(self):
    self.ensure_one()
    
    # Skip for superuser
    if self.id == self.env.ref('base.user_admin').id:
        _logger.info('Skipping access rule regeneration for superuser')
        return
    
    # Continue with normal users
    ...
```

**Purpose**: Ensures administrator account can never be locked out

### 2. Superuser Bypass

**Implementation**:
```python
def check(self, model, mode='read', raise_exception=True):
    user = self.env.user
    
    # Always allow superuser
    if user._is_superuser():
        return True
    
    # Continue with access checks
    ...
```

**Purpose**: System operations always succeed regardless of restrictions

### 3. Domain Validation

**Implementation**:
```python
def _validate_domain(self, domain_str):
    try:
        # Safe evaluation context (no builtins)
        domain = eval(domain_str, {'__builtins__': {}}, {})
        
        # Structure validation
        if not isinstance(domain, list):
            return False
        
        # Content validation
        for item in domain:
            if not self._is_valid_domain_item(item):
                return False
        
        return True
    except Exception:
        return False
```

**Purpose**: Prevents code injection through domain fields

## Security Features

### 1. Domain Injection Prevention

**Threat**: Malicious domain that executes arbitrary code

**Protection**:
- Restricted `eval()` context (no `__builtins__`)
- Domain structure validation
- Safe variable context only
- Syntax error handling

**Example Safe Context**:
```python
safe_context = {
    '__builtins__': {},  # No built-in functions
    'user': self.user_id,  # Controlled objects only
    'uid': self.user_id.id,
    'company': self.user_id.company_id,
    'company_id': self.user_id.company_id.id,
}
```

### 2. SQL Injection Prevention

**Threat**: Domain manipulated to inject SQL

**Protection**:
- Odoo ORM handles all queries
- No raw SQL execution
- Domain validated before use
- ORM parameterization

### 3. Privilege Escalation Prevention

**Threat**: User modifies own restrictions

**Protection**:
```xml
<record id="rule_user_model_restriction_own" model="ir.rule">
    <field name="domain_force">[('user_id', '=', user.id)]</field>
    <field name="perm_read" eval="True"/>
    <field name="perm_write" eval="False"/>  <!-- Users cannot modify -->
    <field name="perm_create" eval="False"/>
    <field name="perm_unlink" eval="False"/>
</record>
```

### 4. Configuration Tampering Prevention

**Threat**: Direct database modification

**Protection**:
- Database constraints (UNIQUE, NOT NULL)
- ORM-level validation
- Transaction rollback on error
- Audit logging

### 5. Bypass Prevention

**Threat**: User finds alternative path to restricted model

**Protection**:
- All access methods override (`check`, `_compute_domain`, `get_views`)
- Menu filtering at multiple levels
- View architecture modification
- API-level enforcement

## Compliance Features

### 1. Audit Trail

**Tracked Events**:
- Restriction creation
- Restriction modification
- Restriction deletion
- Permission changes
- Last update timestamp

**Implementation**:
```python
last_restriction_update = fields.Datetime(
    string='Last Restriction Update',
    readonly=True,
    help='Timestamp of the last access restriction modification'
)
```

### 2. Access Logging

**Enable Detailed Logging**:
```python
import logging
_logger = logging.getLogger(__name__)
_logger.setLevel(logging.INFO)

# Logs generated:
# - User access attempts
# - Permission denials
# - Domain evaluations
# - Rule regenerations
```

### 3. Configuration Validation

**Constraints Enforced**:
- One restriction per user per model (UNIQUE)
- Valid domain syntax (CHECK)
- Logical permission dependencies (WARNING)
- Active flag for soft deletion

## Security Best Practices

### For Administrators

1. **Principle of Least Privilege**
   - Grant only necessary permissions
   - Start restrictive, then loosen as needed
   - Review permissions regularly

2. **Domain Complexity**
   - Keep domains simple and readable
   - Test domains before deployment
   - Document complex logic

3. **Regular Audits**
   - Review active restrictions monthly
   - Check for unused restrictions
   - Verify user role alignment

4. **Backup Strategy**
   - Export restriction configurations
   - Document critical restrictions
   - Test restore procedures

### For Developers

1. **Secure Coding**
   - Never bypass security checks
   - Use ORM methods, not raw SQL
   - Validate all user input

2. **Testing**
   - Test with restricted users
   - Verify access denials work
   - Check for bypass paths

3. **Code Review**
   - Review security-related changes
   - Audit custom extensions
   - Check for vulnerabilities

## Common Security Scenarios

### Scenario 1: Read-Only Access

**Use Case**: User can view but not modify data

**Configuration**:
```
allow_read = True
allow_write = False
allow_create = False
allow_delete = False
hide_edit_button = True
hide_delete_button = True
```

**Security**: User cannot modify data via UI or API

### Scenario 2: Own Records Only

**Use Case**: User can only access records they created

**Configuration**:
```
allow_read = True
allow_write = True
allow_create = True
allow_delete = False
domain_restriction = [('create_uid', '=', uid)]
```

**Security**: Database-level filtering ensures isolation

### Scenario 3: Department Isolation

**Use Case**: Users only see their department's data

**Configuration**:
```
allow_read = True
allow_write = True
allow_create = True
allow_delete = True
domain_restriction = [('department_id', '=', user.department_id.id)]
```

**Security**: Multi-tenant isolation at record level

### Scenario 4: Time-Based Access

**Use Case**: Restrict editing old records

**Configuration**:
```python
# Custom domain with date logic
domain = [
    ('create_date', '>=', (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
]
```

**Security**: Prevents modification of historical data

## Vulnerability Assessment

### Known Limitations

1. **Group Inheritance**
   - Issue: User might inherit permissions from groups
   - Mitigation: Advanced restrictions override group permissions
   - Recommendation: Carefully manage group membership

2. **API Access**
   - Issue: Direct API calls might bypass UI restrictions
   - Mitigation: Security enforced at ORM level (affects API)
   - Recommendation: Test API access for restricted users

3. **Superuser Bypass**
   - Issue: Cron jobs run as superuser
   - Mitigation: Intentional design for system operations
   - Recommendation: Audit scheduled actions

### Addressed Vulnerabilities

✅ **SQL Injection**: Prevented via ORM
✅ **Domain Injection**: Restricted eval context
✅ **Privilege Escalation**: Record-level rules
✅ **Configuration Tampering**: Database constraints
✅ **Session Hijacking**: Standard Odoo session security
✅ **CSRF**: Standard Odoo CSRF protection

## Security Checklist

### Pre-Deployment

- [ ] Review all configured restrictions
- [ ] Test with actual user accounts
- [ ] Verify admin account is not restricted
- [ ] Test domain restrictions thoroughly
- [ ] Document security policies
- [ ] Train administrators on usage
- [ ] Set up monitoring and logging

### Post-Deployment

- [ ] Monitor access denial logs
- [ ] Review restriction effectiveness
- [ ] Audit user feedback
- [ ] Check for bypass attempts
- [ ] Update restrictions as needed
- [ ] Document changes

### Regular Maintenance

- [ ] Monthly restriction audit
- [ ] Quarterly security review
- [ ] Annual penetration testing
- [ ] Continuous monitoring
- [ ] Incident response plan

## Incident Response

### Access Denial Issues

1. **Verify restriction configuration**
2. **Check user groups and permissions**
3. **Review domain syntax**
4. **Test with admin account**
5. **Check Odoo logs**

### Suspected Bypass

1. **Isolate affected user**
2. **Review access logs**
3. **Check for alternative access paths**
4. **Verify restriction is active**
5. **Report to development team**

### Configuration Error

1. **Backup current configuration**
2. **Disable affected restrictions**
3. **Test corrected configuration**
4. **Apply fixes incrementally**
5. **Document lessons learned**

## Compliance Mappings

### GDPR
- **Right to Access**: Domain restrictions can limit data visibility
- **Data Minimization**: Restrict access to necessary data only
- **Purpose Limitation**: Use domain restrictions for purpose-based access

### SOC 2
- **Access Controls**: Per-user restrictions align with CC6.1
- **Audit Logging**: Timestamp tracking supports CC7.2
- **Change Management**: Restriction versioning supports CC8.1

### ISO 27001
- **A.9.2.1**: User registration and de-registration
- **A.9.2.2**: User access provisioning
- **A.9.4.1**: Information access restriction

## Security Contact

For security concerns or vulnerabilities:
- **Email**: security@example.com
- **Response Time**: 24 hours
- **Severity Levels**: Critical (P0), High (P1), Medium (P2), Low (P3)

---

**Security Version**: 1.0  
**Last Security Audit**: 2024  
**Next Review**: Quarterly
