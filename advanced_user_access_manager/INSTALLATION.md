# Installation Guide - Advanced Universal User Access Manager

## 📦 Quick Installation

### Method 1: Standard Odoo Module Installation

#### Step 1: Copy Module to Addons Directory

```bash
# Navigate to your Odoo addons directory
cd /opt/odoo/addons

# Or if using custom addons path
cd /path/to/your/custom/addons

# Copy the module
cp -r /path/to/advanced_user_access_manager .

# Set proper permissions
sudo chown -R odoo:odoo advanced_user_access_manager
sudo chmod -R 755 advanced_user_access_manager
```

#### Step 2: Restart Odoo Server

```bash
# For systemd-managed Odoo
sudo systemctl restart odoo

# Or if running manually
/path/to/odoo/odoo-bin -c /etc/odoo/odoo.conf --stop-after-init

# Start normally
/path/to/odoo/odoo-bin -c /etc/odoo/odoo.conf
```

#### Step 3: Update Apps List

1. Login to Odoo as **Administrator**
2. Activate **Developer Mode**:
   - Settings → Activate the developer mode
   - Or append `?debug=1` to URL

3. Go to **Apps** menu
4. Remove the "Apps" filter
5. Click **Update Apps List**
6. Click **Update** in the confirmation dialog

#### Step 4: Install the Module

1. Search for "Advanced Universal User Access Manager"
2. Click **Install** button
3. Wait for installation to complete (usually 5-10 seconds)

#### Step 5: Verify Installation

1. Go to **Settings** → **Users & Companies** → **Users**
2. Open any user record
3. Look for the **Advanced Access Manager** tab
4. You should also see a new menu: **Advanced Access** in the main menu

---

## 🐳 Docker Installation

### Using Docker Compose

Add the module to your `docker-compose.yml`:

```yaml
version: '3.8'

services:
  odoo:
    image: odoo:18.0
    depends_on:
      - db
    ports:
      - "8069:8069"
    volumes:
      - odoo-web-data:/var/lib/odoo
      - ./config:/etc/odoo
      - ./addons:/mnt/extra-addons
      - ./advanced_user_access_manager:/mnt/extra-addons/advanced_user_access_manager
    environment:
      - HOST=db
      - USER=odoo
      - PASSWORD=odoo

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=postgres
      - POSTGRES_PASSWORD=odoo
      - POSTGRES_USER=odoo
    volumes:
      - odoo-db-data:/var/lib/postgresql/data

volumes:
  odoo-web-data:
  odoo-db-data:
```

Then:

```bash
# Start containers
docker-compose up -d

# Install module via Odoo UI (Steps 3-5 above)
```

---

## 🔧 Configuration

### Odoo Configuration File

Add the module path to your `odoo.conf`:

```ini
[options]
addons_path = /opt/odoo/addons,/opt/odoo/custom/addons,/path/to/advanced_user_access_manager
```

### File Permissions

Ensure proper permissions:

```bash
# Odoo user must own the files
sudo chown -R odoo:odoo /path/to/advanced_user_access_manager

# Set directory permissions
sudo find /path/to/advanced_user_access_manager -type d -exec chmod 755 {} \;

# Set file permissions
sudo find /path/to/advanced_user_access_manager -type f -exec chmod 644 {} \;
```

---

## 🧪 Post-Installation Testing

### Test 1: Basic Functionality

```python
# Run from Odoo shell
odoo-bin shell -c /etc/odoo/odoo.conf -d your_database

# In the shell
>>> env['res.users'].search([('id', '=', 2)]).enable_advanced_restrictions = True
>>> env.cr.commit()
>>> exit()
```

### Test 2: Create Sample Restriction

1. Go to **Settings** → **Users & Companies** → **Users**
2. Select a non-admin user
3. Go to **Advanced Access Manager** tab
4. Enable **Enable Advanced Access Restrictions**
5. Add a restriction:
   - Model: Product (product.product)
   - Allow Read: ✅
   - All others: ❌
6. Click **Apply Restrictions**
7. Login as that user and verify access

### Test 3: Verify Menu Hiding

1. Configure a restriction with **Hide Menu** enabled
2. Login as the restricted user
3. Verify the menu is hidden
4. Login as admin and verify menu is still visible

---

## 🐞 Troubleshooting Installation

### Issue 1: Module Not Appearing in Apps List

**Cause**: Module path not in addons_path or Apps list not updated

**Solution**:
```bash
# Verify module is in correct location
ls -la /opt/odoo/addons/advanced_user_access_manager

# Check odoo.conf
grep addons_path /etc/odoo/odoo.conf

# Update apps list with -u flag
odoo-bin -c /etc/odoo/odoo.conf -d your_database --stop-after-init -u base
```

### Issue 2: Installation Fails

**Cause**: Missing dependencies or syntax errors

**Solution**:
```bash
# Check Odoo logs
tail -f /var/log/odoo/odoo-server.log

# Verify Python syntax
python3 -m py_compile /path/to/advanced_user_access_manager/models/*.py

# Check manifest
python3 -c "import ast; ast.literal_eval(open('/path/to/advanced_user_access_manager/__manifest__.py').read())"
```

### Issue 3: Permission Denied Errors

**Cause**: Incorrect file permissions

**Solution**:
```bash
# Fix ownership
sudo chown -R odoo:odoo /path/to/advanced_user_access_manager

# Fix permissions
sudo chmod -R 755 /path/to/advanced_user_access_manager
```

### Issue 4: Import Errors

**Cause**: Missing Python dependencies

**Solution**:
```bash
# The module only requires standard Odoo dependencies
# If you get import errors, check Odoo installation:
pip3 install -r /opt/odoo/requirements.txt
```

---

## 🔄 Uninstallation

### Safe Uninstallation Steps

1. **Backup Database First**:
   ```bash
   pg_dump -U odoo -h localhost your_database > backup_before_uninstall.sql
   ```

2. **Disable All Restrictions**:
   - Go to **Advanced Access** → **Model Access Restrictions**
   - Delete or deactivate all restrictions
   - This prevents orphaned data

3. **Uninstall Module**:
   - Go to **Apps**
   - Find "Advanced Universal User Access Manager"
   - Click **Uninstall**
   - Confirm the action

4. **Clean Up** (Optional):
   ```bash
   # Remove module files
   rm -rf /opt/odoo/addons/advanced_user_access_manager
   
   # Restart Odoo
   sudo systemctl restart odoo
   ```

---

## 📊 System Requirements

| Requirement | Minimum | Recommended |
|------------|---------|-------------|
| Odoo Version | 18.0 | 18.0 latest |
| Python | 3.10 | 3.11+ |
| PostgreSQL | 12 | 15+ |
| RAM | 2 GB | 4 GB+ |
| CPU | 2 cores | 4 cores+ |
| Disk Space | 10 MB | 50 MB |

---

## 🔐 Security Considerations

### During Installation

1. **Never install as root user**
2. **Always use dedicated Odoo user**
3. **Review module code before installation** (open source!)
4. **Test in development environment first**
5. **Backup database before installation**

### After Installation

1. **Limit access to Advanced Access Manager menu** (default: only system admins)
2. **Regularly audit configured restrictions**
3. **Monitor Odoo logs for unusual access patterns**
4. **Keep module updated**

---

## 📝 Environment-Specific Installation

### Development Environment

```bash
# Clone from repository
git clone <repository_url> advanced_user_access_manager

# Symlink to Odoo addons
ln -s /path/to/advanced_user_access_manager /opt/odoo/dev/addons/

# Install with auto-reload
odoo-bin -c dev.conf --dev=all
```

### Production Environment

```bash
# Use specific version/tag
git clone -b v18.0.1.0.0 <repository_url> advanced_user_access_manager

# Copy (don't symlink) to addons
cp -r advanced_user_access_manager /opt/odoo/production/addons/

# Install without dev mode
odoo-bin -c production.conf
```

### Multi-Instance Setup

```bash
# Instance 1
ln -s /path/to/advanced_user_access_manager /opt/odoo/instance1/addons/

# Instance 2
ln -s /path/to/advanced_user_access_manager /opt/odoo/instance2/addons/

# Each instance manages its own restrictions independently
```

---

## ✅ Installation Checklist

- [ ] Module files copied to addons directory
- [ ] Proper file permissions set
- [ ] Odoo server restarted
- [ ] Apps list updated
- [ ] Module installed successfully
- [ ] Advanced Access Manager tab visible in user form
- [ ] Test restriction created and working
- [ ] Documentation reviewed
- [ ] Team trained on usage

---

## 🆘 Getting Help

If you encounter issues during installation:

1. **Check Odoo Logs**: `/var/log/odoo/odoo-server.log`
2. **Enable Debug Mode**: Settings → Activate developer mode
3. **Review Documentation**: Read `README.md` and `ARCHITECTURE.md`
4. **GitHub Issues**: Report bugs or ask questions
5. **Community Forum**: Post on Odoo community forums

---

**Installation Time**: ~5-10 minutes  
**Difficulty Level**: Easy (Basic Odoo knowledge required)  
**Support**: Community-driven
