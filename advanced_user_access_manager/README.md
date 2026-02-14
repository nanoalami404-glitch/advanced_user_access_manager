# Advanced Universal User Access Manager

## 🎯 Overview

The **Advanced Universal User Access Manager** is a production-ready Odoo 18 Community module that provides enterprise-grade, dynamic, model-agnostic per-user access control for ALL models in your Odoo instance.

Unlike traditional Odoo security that relies on groups, this module allows administrators to configure granular permissions for individual users on ANY model - including standard Odoo models, custom modules, third-party modules, and future installations.

## ✨ Key Features

### 🌐 Universal Model Support
- **Works with ALL models** - No hardcoded model names or IDs
- Automatically detects all installed models via `ir.model`
- Supports standard Odoo models (sale, purchase, inventory, accounting, etc.)
- Supports custom and third-party modules
- Future-proof: Automatically works with newly installed modules

### 🔐 Granular Per-User Access Control
- **CRUD Permissions**: Fine-grained control over Read, Write, Create, Delete
- **Menu Control**: Dynamically hide menus based on model access
- **Button Control**: Hide Create/Edit/Delete buttons per user per model
- **Domain Restrictions**: Filter accessible records using dynamic domains
- **Multi-company Compatible**: Works seamlessly in multi-company environments

### ⚡ Dynamic & Intelligent
- Automatic ACL (Access Control List) generation
- Dynamic record rule creation
- Real-time permission updates
- Intelligent caching for performance
- No Odoo core modifications required

### 🛡️ Enterprise-Grade Security
- Admin and superuser protection (cannot be restricted)
- Safe domain validation to prevent injection
- Audit trail of restriction changes
- Conflict prevention (one restriction per user per model)
- Graceful fallback on misconfiguration

### 🎨 Professional UI
- Clean, intuitive interface integrated into user management
- Smart buttons and statistics
- Editable tree view for quick configuration
- Domain testing capabilities
- Real-time permission summary

## 📋 Requirements

- **Odoo Version**: 18.0 Community or Enterprise
- **Python**: 3.10+
- **Dependencies**: Base Odoo modules (base, web)

## 🚀 Installation

### Step 1: Download the Module

```bash
cd /path/to/odoo/addons
git clone <repository_url> advanced_user_access_manager
# or download and extract the ZIP file
```

### Step 2: Update Apps List

1. Login to Odoo as Administrator
2. Go to **Apps** menu
3. Click **Update Apps List**
4. Search for "Advanced Universal User Access Manager"

### Step 3: Install the Module

1. Find the module in the Apps list
2. Click **Install**
3. Wait for installation to complete

### Step 4: Verify Installation

1. Go to **Settings** → **Users & Companies** → **Users**
2. Open any user record
3. You should see a new tab: **Advanced Access Manager**

## 📖 Usage Guide

### Basic Configuration

#### 1. Enable Advanced Restrictions for a User

1. Go to **Settings** → **Users & Companies** → **Users**
2. Select the user you want to configure
3. Go to the **Advanced Access Manager** tab
4. Enable the **Enable Advanced Access Restrictions** toggle

#### 2. Add Model Restrictions

In the **Model Access Restrictions** section:

1. Click **Add a line**
2. Select a **Model** (e.g., "Sales Order", "Invoice", "Product")
3. Configure **CRUD Permissions**:
   - ✅ **Allow Read**: User can view records
   - ✅ **Allow Write**: User can edit records
   - ✅ **Allow Create**: User can create new records
   - ✅ **Allow Delete**: User can delete records

4. Configure **UI Controls**:
   - ✅ **Hide Menu**: Hide menu items for this model
   - ✅ **Hide Create Button**: Remove Create button
   - ✅ **Hide Edit Button**: Remove Edit button
   - ✅ **Hide Delete Button**: Remove Delete button

5. (Optional) Add **Domain Restriction**:
   - Filter which records the user can access
   - Examples:
     - `[('state', '=', 'draft')]` - Only draft records
     - `[('user_id', '=', user.id)]` - Only own records
     - `[('company_id', '=', user.company_id.id)]` - Only company records

#### 3. Apply Restrictions

Click the **Apply Restrictions** button to activate the configuration.

### Advanced Configuration

#### Domain Restrictions

Domain restrictions allow you to filter which records a user can access. You can use dynamic variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `user` | Current user object | `[('user_id', '=', user.id)]` |
| `uid` | Current user ID | `[('create_uid', '=', uid)]` |
| `company` | User's company | `[('company_id', '=', company.id)]` |
| `company_id` | User's company ID | `[('company_id', '=', company_id)]` |

**Example Domains:**

```python
# Only records in draft state
[('state', '=', 'draft')]

# Only records owned by the user
[('user_id', '=', user.id)]

# Only records from user's company
[('company_id', '=', user.company_id.id)]

# Multiple conditions (AND)
['&', ('state', '=', 'draft'), ('user_id', '=', user.id)]

# Multiple conditions (OR)
['|', ('state', '=', 'draft'), ('state', '=', 'sent')]

# Complex conditions
['&', ('company_id', '=', user.company_id.id), '|', ('state', '=', 'draft'), ('user_id', '=', user.id)]
```

#### Test Domain

Before applying, you can test your domain:

1. Configure your domain restriction
2. Click **Test Domain** button
3. System will show how many records match your filter

### Example Use Cases

#### Use Case 1: Read-Only User for Sales

**Scenario**: Create a user who can only view sales orders but cannot create, edit, or delete them.

**Configuration**:
- Model: `sale.order` (Sales Order)
- Allow Read: ✅
- Allow Write: ❌
- Allow Create: ❌
- Allow Delete: ❌
- Hide Create Button: ✅
- Hide Edit Button: ✅
- Hide Delete Button: ✅

#### Use Case 2: Department-Specific Access

**Scenario**: Restrict a user to only see sales orders from their own department.

**Configuration**:
- Model: `sale.order`
- Allow Read: ✅
- Allow Write: ✅
- Allow Create: ✅
- Allow Delete: ❌
- Domain: `[('team_id.user_id', '=', user.id)]`

#### Use Case 3: Limited Product Access

**Scenario**: User can only manage products they created.

**Configuration**:
- Model: `product.product`
- Allow Read: ✅
- Allow Write: ✅
- Allow Create: ✅
- Allow Delete: ❌
- Domain: `[('create_uid', '=', uid)]`

#### Use Case 4: Hide Entire Modules

**Scenario**: Hide accounting completely from a user.

**Configuration**:
- Model: `account.move` (Journal Entries)
- Hide Menu: ✅
- All CRUD: ❌

- Model: `account.payment` (Payments)
- Hide Menu: ✅
- All CRUD: ❌

(Repeat for all accounting models)

## 🏗️ Architecture

### Module Structure

```
advanced_user_access_manager/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── res_users.py                  # User model extension
│   ├── user_model_restriction.py     # Restriction configuration model
│   ├── access_engine.py              # Core access management engine
│   ├── ir_model_access.py            # ACL override
│   ├── ir_rule.py                    # Record rule override
│   ├── ir_ui_menu.py                 # Menu visibility override
│   └── base_model.py                 # Universal view modification
├── security/
│   ├── ir.model.access.csv           # Module access rights
│   └── security.xml                  # Security rules and groups
├── views/
│   ├── res_users_view.xml            # User form extension
│   └── user_model_restriction_view.xml # Restriction management views
├── data/
│   └── default_data.xml              # Default configuration data
├── static/
│   └── src/
│       └── js/
│           └── form_controller.js    # Frontend controller patches
└── README.md
```

### Core Components

#### 1. **res.users Extension**
- Adds `enable_advanced_restrictions` field
- Adds `model_restriction_ids` One2many relationship
- Provides restriction management actions
- Triggers access rule regeneration

#### 2. **user.model.restriction Model**
- Stores per-user, per-model configuration
- Validates domain syntax
- Enforces uniqueness constraints
- Provides domain testing functionality

#### 3. **Access Engine**
- Generates `ir.model.access` records dynamically
- Creates `ir.rule` records for domain restrictions
- Manages user-specific security groups
- Handles cleanup and regeneration

#### 4. **Model Overrides**
- **ir.model.access**: Intercepts permission checks
- **ir.rule**: Applies dynamic domain restrictions
- **ir.ui.menu**: Filters menu visibility
- **base**: Modifies view architecture to hide buttons

### How It Works

1. **Configuration Phase**:
   - Admin configures restrictions for a user
   - System validates configuration (domain syntax, permissions logic)

2. **Generation Phase**:
   - Access Engine generates `ir.model.access` records
   - Creates `ir.rule` records for domain-based restrictions
   - Creates user-specific groups if needed
   - Links rules to groups and users

3. **Runtime Phase**:
   - User attempts to access a model
   - `ir.model.access.check()` intercepts the request
   - System checks if user has advanced restrictions
   - Applies configured permissions or falls back to standard Odoo security
   - `ir.rule._compute_domain()` applies domain restrictions
   - `ir.ui.menu._visible_menu_ids()` filters menu visibility
   - `base.get_views()` modifies view architecture to hide buttons

4. **Cache Management**:
   - System clears caches after configuration changes
   - Ensures changes take effect immediately
   - Optimizes performance for repeated checks

## 🔧 Technical Details

### Permission Logic

The module implements a **layered security approach**:

1. **Superuser Check**: Admin (uid=1) always bypasses restrictions
2. **Advanced Restrictions Check**: If enabled for user, check restrictions
3. **Standard Odoo Security**: Falls back to group-based permissions

### Performance Considerations

- **Caching**: Leverages Odoo's built-in cache mechanisms
- **Lazy Loading**: Only generates rules when needed
- **Optimized Queries**: Efficient database queries with proper indexes
- **Batch Processing**: Bulk regeneration support

### Security Safeguards

1. **Admin Protection**: Cannot restrict administrator user
2. **Superuser Bypass**: System always respects superuser privileges
3. **Domain Validation**: Prevents malicious domain injection
4. **Safe Evaluation**: Uses restricted eval context for domains
5. **Audit Trail**: Tracks restriction changes with timestamps

### Multi-Company Support

The module is fully compatible with Odoo's multi-company architecture:

- Respects company-based record rules
- Supports company-specific domains
- Works with company switching
- Maintains company isolation

## 🐛 Troubleshooting

### Common Issues

#### Issue 1: Restrictions Not Applied

**Symptoms**: User can still access restricted models

**Solutions**:
1. Verify **Enable Advanced Access Restrictions** is checked
2. Click **Apply Restrictions** button
3. Check if user has admin privileges (cannot be restricted)
4. Verify restriction is **Active**
5. Check Odoo logs for errors

#### Issue 2: Domain Not Working

**Symptoms**: Domain restriction doesn't filter records

**Solutions**:
1. Click **Test Domain** to validate syntax
2. Check for typos in field names
3. Verify field exists in the model
4. Use correct domain syntax: `[('field', 'operator', 'value')]`
5. Check Odoo logs for domain evaluation errors

#### Issue 3: Menus Still Visible

**Symptoms**: Menus not hidden despite configuration

**Solutions**:
1. Verify **Hide Menu** is checked
2. Clear browser cache
3. Logout and login again
4. Check if menu is linked to the correct model
5. Verify user doesn't have multiple paths to the same menu

#### Issue 4: Performance Degradation

**Symptoms**: System slowdown after installing module

**Solutions**:
1. Check number of restrictions per user (keep it reasonable)
2. Optimize complex domains
3. Review database indexes
4. Enable Odoo's query optimization
5. Monitor server resources

### Debug Mode

Enable debug mode for detailed logs:

```python
import logging
_logger = logging.getLogger(__name__)
_logger.setLevel(logging.DEBUG)
```

Check logs at: `/var/log/odoo/odoo-server.log`

## 🔄 Upgrade & Migration

### Upgrading the Module

```bash
# Stop Odoo service
sudo systemctl stop odoo

# Update module files
cd /path/to/odoo/addons/advanced_user_access_manager
git pull origin main

# Upgrade module in Odoo
sudo systemctl start odoo
# Then in Odoo: Apps → Advanced Universal User Access Manager → Upgrade
```

### Data Migration

The module preserves all configuration during upgrades. No manual migration needed.

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This module is licensed under **LGPL-3** (GNU Lesser General Public License v3.0)

## 👨‍💻 Author

**Odoo Security Architect**

## 📞 Support

For issues, questions, or feature requests:
- GitHub Issues: [Create an issue]
- Email: support@example.com
- Documentation: [Full documentation]

## 🙏 Acknowledgments

Built with ❤️ for the Odoo community

---

**Version**: 18.0.1.0.0  
**Last Updated**: 2024  
**Compatibility**: Odoo 18.0 Community & Enterprise
