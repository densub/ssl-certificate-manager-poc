# Advanced Application Discovery Guide

## Overview

The SSL Certificate Manager now includes an **Advanced Discovery Engine** that automatically detects input and output fields in your Express/Node.js applications without requiring manual configuration files. This intelligent system scans your application code via SSH and discovers:

- 📝 **Input Fields**: HTML forms, React components, API request bodies
- 📤 **Output Fields**: Database operations, API responses, file writes
- 🔍 **Sensitive Data**: Automatic detection of PII and sensitive information
- 🔐 **Encryption Recommendations**: Smart suggestions based on data sensitivity

---

## How It Works

### 1. SSH-Based Code Scanning

When you add an application, the system connects to your server via SSH and scans the application directory specified in the `appPath` field.

**What gets scanned:**
- JavaScript files (`.js`)
- TypeScript files (`.ts`)
- React components (`.jsx`, `.tsx`)
- HTML files (`.html`)
- JSON configuration files (`.json`)

**What gets excluded:**
- `node_modules/` directory
- `.git/` directory
- `dist/` and `build/` directories
- Other non-code files

### 2. Intelligent Pattern Recognition

The discovery engine uses sophisticated regex patterns and code analysis to identify:

#### Input Field Detection

**HTML Forms:**
```html
<input name="email" type="email">
<input name="password" type="password">
<textarea name="comments"></textarea>
<select name="country"></select>
```
✅ **Detected as**: Input fields with field type and name

**Express Route Bodies:**
```javascript
app.post('/api/users', (req, res) => {
  const { email, password, firstName } = req.body;
  // ...
});
```
✅ **Detected as**: API input fields with endpoint and method

**React Component State:**
```javascript
const [email, setEmail] = useState('');
<TextField name="username" />
<Input name="password" type="password" />
```
✅ **Detected as**: Component input fields

#### Output Field Detection

**Database Operations:**
```javascript
// MongoDB
db.collection('users').insertOne({
  email, password, profile
});

// SQL
INSERT INTO users (email, password, name) VALUES (?, ?, ?);

// ORM (Sequelize)
User.create({ email, password, firstName });
```
✅ **Detected as**: Database output fields with destination

**API Responses:**
```javascript
res.json({
  id, email, token, userData
});
```
✅ **Detected as**: API output fields

### 3. Sensitivity Analysis

The system automatically flags fields as sensitive or PII based on field names:

**Sensitive Keywords:**
- `password`, `secret`, `token`, `auth`, `key`
- `ssn`, `credit`, `card`, `cvv`, `pin`
- `account`, `salary`, `income`, `medical`

**PII (Personally Identifiable Information):**
- `email`, `phone`, `address`, `name`
- `dob`, `birthdate`, `passport`, `license`

**Visual Indicators:**
- 🔴 **Sensitive**: Red badge for highly sensitive data
- ⚠️ **PII**: Orange badge for personal information
- ⚡ **Encryption Recommended**: Blue notification for unencrypted sensitive fields

---

## Configuration Guide

### Step 1: Add Your Application

Navigate to the Application Management page and click "Add Application":

```json
{
  "name": "My Express App",
  "url": "https://myapp.example.com",
  "sshHost": "192.168.1.100",
  "sshPort": 22,
  "sshUsername": "ubuntu",
  "sshAuthMethod": "password",
  "sshPassword": "your-password",
  "appPath": "/home/ubuntu/my-express-app",
  "webServer": "nginx",
  "framework": "express"
}
```

### Step 2: Automatic Discovery

Once the application is added, the system automatically:

1. ✅ Connects to your server via SSH
2. ✅ Scans the application directory
3. ✅ Analyzes code files for input/output patterns
4. ✅ Detects sensitive fields
5. ✅ Generates encryption recommendations
6. ✅ Displays results in the dashboard

### Step 3: Review Discovered Fields

**Input Field Tracking Tab:**
- View all discovered input fields
- See sensitivity classifications (Sensitive, PII)
- Check encryption status
- Configure encryption per field

**Output Field Tracking Tab:**
- View all discovered output fields
- See database destinations
- Track API responses
- Configure server-side encryption

### Step 4: Configure Encryption

For each sensitive field:

1. Click the **"Configure"** button
2. Select encryption type:
   - **Client-side**: Encrypt in browser before transmission
   - **Server-side**: Encrypt on backend before storage
   - **End-to-end**: Encrypted throughout entire flow
3. Choose encryption method:
   - **AES-256-GCM**: Modern authenticated encryption (recommended)
   - **ChaCha20-Poly1305**: Alternative authenticated encryption
   - **Kyber-768**: Post-quantum secure encryption
4. Save configuration

---

## Discovery Algorithm Details

### File Structure Scanning

```python
find {app_path} -type f \(
    -name "*.js" -o
    -name "*.ts" -o
    -name "*.jsx" -o
    -name "*.tsx" -o
    -name "*.html" -o
    -name "*.json"
\) ! -path "*/node_modules/*" ! -path "*/.git/*"
```

### Express Route Discovery

**Patterns matched:**
```python
r"(?:app|router)\.(get|post|put|patch|delete)\s*\(\s*['\"]([^'\"]+)['\"]"
r"req\.body\.(\w+)"
r"const\s*\{([^}]+)\}\s*=\s*req\.body"
```

**Example detection:**
```javascript
// Original code:
app.post('/api/register', (req, res) => {
  const { email, password, username } = req.body;
  // ...
});

// Discovered:
{
  "endpoint": "POST /api/register",
  "inputFields": ["email", "password", "username"],
  "source": "/path/to/routes/auth.js"
}
```

### Database Schema Discovery

**MongoDB patterns:**
```python
r'db\.collection\(["\'](\w+)["\']\)'
r'\.insertOne\s*\(\s*\{([^}]+)\}'
r'\.updateOne\s*\([^,]+,\s*\{\s*\$set\s*:\s*\{([^}]+)\}'
```

**SQL patterns:**
```python
r'INSERT\s+INTO\s+(\w+)\s*\(([^)]+)\)'
r'UPDATE\s+(\w+)\s+SET\s+([^W]+)WHERE'
```

**ORM patterns:**
```python
r'\.create\s*\(\s*\{([^}]+)\}'
r'Model\.define\s*\([^,]+,\s*\{([^}]+)\}'
```

### HTML Input Detection

**Patterns matched:**
```python
r'<input[^>]*name\s*=\s*["\']([^"\']+)["\'][^>]*>'
r'<input[^>]*id\s*=\s*["\']([^"\']+)["\'][^>]*>'
r'<textarea[^>]*name\s*=\s*["\']([^"\']+)["\'][^>]*>'
r'<select[^>]*name\s*=\s*["\']([^"\']+)["\'][^>]*>'
```

**Type detection:**
```python
r'type\s*=\s*["\']([^"\']+)["\']'
```

---

## Field Data Structure

### Discovered Input Field

```json
{
  "id": "abc123def456",
  "fieldName": "email",
  "fieldType": "email",
  "dataType": "email",
  "source": "/home/ubuntu/app/routes/auth.js",
  "endpoint": "POST /api/register",
  "encrypted": false,
  "encryptionType": null,
  "encryptionSide": "client",
  "isSensitive": false,
  "isPII": true,
  "encryptionRecommended": true,
  "recommendedEncryption": "client_side",
  "recommendedMethod": "aes_256_gcm",
  "timestamp": "2025-11-14T15:30:00Z"
}
```

### Discovered Output Field

```json
{
  "id": "def456ghi789",
  "fieldName": "password",
  "fieldType": "password",
  "dataType": "string",
  "source": "/home/ubuntu/app/models/user.js",
  "destination": "MongoDB: users collection",
  "encrypted": false,
  "encryptionType": null,
  "encryptionSide": "server",
  "isSensitive": true,
  "isPII": false,
  "encryptionRecommended": true,
  "recommendedEncryption": "server_side",
  "recommendedMethod": "aes_256_gcm",
  "dataSize": "Unknown",
  "timestamp": "2025-11-14T15:30:00Z"
}
```

---

## Discovery Summary & Recommendations

After discovery completes, you'll see a summary:

```json
{
  "summary": {
    "totalInputFields": 15,
    "totalOutputFields": 12,
    "sensitiveInputFields": 5,
    "sensitiveOutputFields": 6,
    "encryptionCoverage": 0.0,
    "recommendations": [
      {
        "priority": "high",
        "category": "input_encryption",
        "message": "Found 5 sensitive input fields. Implement client-side encryption."
      },
      {
        "priority": "high",
        "category": "output_encryption",
        "message": "Found 6 sensitive output fields. Implement database encryption."
      },
      {
        "priority": "medium",
        "category": "transport_security",
        "message": "Found 8 API endpoints. Ensure TLS 1.3 is enabled."
      }
    ]
  }
}
```

---

## Troubleshooting

### No Fields Discovered

**Possible causes:**
1. ❌ SSH connection failed
   - **Solution**: Verify SSH credentials and network connectivity

2. ❌ Incorrect application path
   - **Solution**: Ensure `appPath` points to the application root directory

3. ❌ No code files found
   - **Solution**: Check that the directory contains `.js`, `.jsx`, `.ts`, or `.tsx` files

4. ❌ Files are in subdirectories
   - **Solution**: Discovery scans recursively, but ensure files aren't in excluded directories

### SSH Connection Issues

```bash
# Test SSH connection manually:
ssh username@hostname -p 22

# Test application path:
ssh username@hostname "ls -la /path/to/app"

# Test file discovery:
ssh username@hostname "find /path/to/app -name '*.js' | head -10"
```

### Discovery Performance

For large applications:
- Discovery is limited to first 50 files per category for performance
- Adjust in `advanced_discovery.py` if needed:
  ```python
  for file_path in all_js_files[:50]:  # Increase this number
  ```

---

## Alternative: Manual Configuration

If automatic discovery doesn't work for your use case, you can still use manual configuration:

Create `quantumguard.yaml` in your application directory:

```yaml
# quantumguard.yaml
inputFields:
  - name: email
    type: email
    page: /register
    encrypted: false
    encryptionType: AES-256-GCM
    encryptionSide: client

  - name: password
    type: password
    page: /login
    encrypted: true
    encryptionType: Kyber-768
    encryptionSide: client

outputFields:
  - name: userDocument
    type: object
    destination: MongoDB
    encrypted: true
    encryptionType: AES-256-GCM
    encryptionSide: server
    dataSize: 2KB

layers:
  browser:
    encryptionType: TLS 1.3
  frontend:
    encryptionType: Kyber-768
  backend:
    encryptionType: AES-256-GCM
```

---

## Best Practices

### 1. Regular Re-scanning

Re-run discovery when:
- Adding new API endpoints
- Creating new forms or input fields
- Modifying database schemas
- Changing data handling logic

### 2. Encryption Priority

**High Priority (Encrypt immediately):**
- 🔴 Sensitive fields (passwords, tokens, keys)
- ⚠️ PII fields (email, phone, SSN, address)
- 💳 Financial data (card numbers, account info)

**Medium Priority:**
- User-generated content
- Internal identifiers
- Session data

**Low Priority:**
- Public data
- Non-sensitive configurations
- Cached data

### 3. Encryption Type Selection

| Data Type | Recommended Encryption | Side | Method |
|-----------|----------------------|------|---------|
| Passwords | End-to-end | Client + Server | Kyber-768 or AES-256-GCM |
| Credit Cards | End-to-end | Client + Server | Kyber-768 |
| Email/Phone | Client-side | Client | AES-256-GCM |
| Database Records | Server-side | Server | AES-256-GCM |
| API Responses | Transport | Browser | TLS 1.3 |

### 4. Monitoring

Track encryption coverage:
- **Goal**: 100% of sensitive fields encrypted
- **Monitor**: Dashboard shows encryption statistics
- **Alert**: Red badges indicate unencrypted sensitive data

---

## API Integration

### Trigger Discovery Programmatically

```bash
# Create application and trigger discovery
curl -X POST http://localhost:5000/api/applications \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My App",
    "sshHost": "192.168.1.100",
    "sshPort": 22,
    "sshUsername": "ubuntu",
    "sshPassword": "password",
    "appPath": "/home/ubuntu/app"
  }'
```

### Get Discovered Fields

```bash
# Get application details with discovered fields
curl http://localhost:5000/api/applications/{app_id}

# Response includes:
{
  "fieldData": {
    "inputFields": [...],
    "outputFields": [...]
  },
  "discoverySummary": {
    "totalInputFields": 15,
    "sensitiveInputFields": 5,
    ...
  }
}
```

---

## Advanced Configuration

### Customize Sensitive Patterns

Edit `backend/app/advanced_discovery.py`:

```python
def _analyze_data_flow(self):
    # Add your custom sensitive keywords
    sensitive_keywords = {
        'password', 'secret', 'token',
        # Add custom keywords:
        'api_key', 'private_data', 'confidential'
    }

    pii_keywords = {
        'email', 'phone', 'ssn',
        # Add custom PII keywords:
        'national_id', 'tax_id', 'employee_id'
    }
```

### Add Custom Field Types

```python
def _infer_data_type(self, field_name: str, content: str) -> str:
    type_mappings = {
        'email': 'email',
        'password': 'password',
        # Add custom mappings:
        'uuid': 'string',
        'timestamp': 'datetime',
        'amount': 'currency'
    }
```

---

## Security Considerations

### SSH Credentials

⚠️ **Important**: SSH credentials are stored in-memory for POC purposes.

**Production recommendations:**
1. Use key-based authentication instead of passwords
2. Store credentials in secure vault (AWS Secrets Manager, HashiCorp Vault)
3. Encrypt credentials at rest
4. Implement credential rotation
5. Use least-privilege SSH access

### Discovery Permissions

The discovery process requires:
- Read access to application files
- Ability to list directories
- No write or execute permissions needed

### Data Privacy

- Discovery analyzes code structure, not runtime data
- No actual user data is accessed or stored
- Sample values are sanitized in metadata
- All discovery happens server-side via SSH

---

## Performance Optimization

### Large Applications

For applications with hundreds of files:

1. **Limit file scanning:**
   ```python
   for file_path in all_js_files[:100]:  # Adjust limit
   ```

2. **Use file type filters:**
   ```python
   # Only scan route files
   route_files = [f for f in files if 'routes' in f or 'api' in f]
   ```

3. **Implement caching:**
   - Cache discovery results
   - Re-scan only on code changes
   - Use file modification timestamps

---

## Roadmap

### Upcoming Features

- 🚀 **Real-time discovery**: Watch for code changes and auto-update
- 🔍 **Deep AST parsing**: Full JavaScript/TypeScript AST analysis
- 🌐 **Multi-language support**: Python, Java, Go, PHP applications
- 🤖 **ML-based detection**: Machine learning for better field classification
- 📊 **Visual data flow**: Interactive diagram of data flow through application
- 🔐 **Auto-encryption**: Automatic code injection for encryption
- ☁️ **Cloud integration**: Direct integration with AWS, GCP, Azure

---

## Support

For issues or questions:
- GitHub Issues: [Report a bug](https://github.com/your-repo/issues)
- Documentation: See `FIELD_DISCOVERY_ENCRYPTION.md` for API details
- Examples: Check `examples/field_discovery_demo.py`

---

## Summary

The Advanced Discovery Engine provides:

✅ **Automatic detection** of input and output fields
✅ **Intelligent sensitivity analysis** for PII and sensitive data
✅ **Smart encryption recommendations** based on data type
✅ **No manual configuration required** for basic use cases
✅ **Flexible fallback** to manual YAML configuration
✅ **Comprehensive dashboard** for field management
✅ **Per-field encryption control** with multiple algorithms

**Get started in 3 steps:**
1. Add your application with SSH credentials
2. Review discovered fields in the dashboard
3. Configure encryption for sensitive fields

Your application's data is now intelligently protected! 🔐
