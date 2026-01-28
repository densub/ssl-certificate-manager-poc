# Application Persistence & Field Discovery Integration

## Updates Made

### 1. Removed YAML Configuration File Requirement

**Before**: Applications required a `quantumguard.yaml` configuration file uploaded manually.

**After**: Applications use automatic field discovery - NO configuration files needed!

#### Changes in Frontend (`CreateApplication.jsx`):

- ✅ Removed "Configuration File Name" input field  
- ✅ Added "Enable automatic field discovery" checkbox (enabled by default)
- ✅ Added discovery method selection:
  - Runtime Request/Response Payloads (default)
  - API Endpoints (OpenAPI/Swagger)
  - Database Schema (PostgreSQL/MongoDB)
- ✅ Updated info box to explain new discovery workflow

### 2. Added Application Persistence

**Before**: Applications were stored in-memory only and lost on server restart.

**After**: Applications are automatically saved to JSON files and persist across restarts!

#### Changes in Backend (`application_manager.py`):

**Added Storage:**
```python
self.storage_dir = 'backend/data/'
self.applications_file = 'backend/data/applications.json'
self.credentials_file = 'backend/data/credentials.json'
```

**Added Methods:**
- `_load_applications()` - Loads applications on startup
- `_save_applications()` - Saves applications to JSON files

**Added Auto-Save to:**
- ✅ `create_application()` - Saves after creation
- ✅ `delete_application()` - Saves after deletion  
- ✅ `_create_demo_application()` - Saves demo app
- ✅ All update methods - Changes persisted automatically

### 3. Application Data Structure

Each application now stores:

```json
{
  "id": "unique-app-id",
  "name": "My Application",
  "url": "https://myapp.com",
  "description": "App description",
  "icon": "🚀",
  "server": "192.168.1.100:22",
  "webServer": "nginx",
  "framework": "react",
  "status": "active|scanning|error",
  "appPath": "/var/www/myapp",
  
  "ssh": {
    "host": "192.168.1.100",
    "port": 22,
    "username": "ubuntu",
    "authMethod": "password|key"
  },
  
  "createdAt": "2025-11-14T10:00:00Z",
  "lastUpdated": "2025-11-14T10:05:00Z",
  
  "inputFields": 10,
  "outputFields": 8,
  "encryptedFields": 5,
  "quantumProof": 3,
  
  "layers": {
    "browser": "active|inactive",
    "frontend": "active|inactive",
    "backend": "active|inactive"
  },
  
  "fieldData": {
    "inputFields": [...],
    "outputFields": [...]
  },
  
  "webServerConfig": {
    "ssl_enabled": true,
    "tls_version": "TLSv1.3",
    "certificate_path": "/etc/ssl/certs/app.crt",
    "ciphers": [...]
  }
}
```

## New Application Creation Workflow

### Step 1: Basic Information
- Application name
- URL
- Description
- Icon selection

### Step 2: SSH Connection
- Host and port
- Username
- Authentication method (password/key)

### Step 3: Application & Discovery Configuration
- Application path on server
- Web server type (nginx/apache)
- Framework selection
- **NEW**: Enable auto-discovery checkbox
- **NEW**: Discovery method selection
- **NEW**: Optional OpenAPI URL or database connection

### What Happens After Creation:

1. ✅ Application profile created in database
2. ✅ SSH connection established
3. ✅ Web server configuration scanned (SSL/TLS)
4. ✅ Application saved to JSON file (persisted!)
5. ✅ **If auto-discovery enabled**:
   - Discovers fields from selected source
   - Detects sensitive data (PII, passwords, etc.)
   - Suggests encryption configurations
   - Populates dashboard automatically

## Storage Files

### `backend/data/applications.json`
Contains all application configurations (excluding sensitive SSH credentials).

### `backend/data/credentials.json`
Contains SSH credentials (should be encrypted in production).

**Note**: Both files are automatically created when first application is added.

## Benefits

### For Users:
✅ No manual configuration files needed
✅ Applications persist across server restarts
✅ Automatic field discovery saves time
✅ Intelligent sensitive data detection
✅ Easy backup (just copy JSON files)

### For Developers:
✅ Simple JSON-based storage (easy to debug)
✅ Clear separation of data and credentials
✅ Easy migration path to database
✅ Automatic save on all mutations

## Migration to Database (Future)

The current JSON storage can be easily migrated to a database:

1. Create database schema matching the JSON structure
2. Update `_load_applications()` to query database
3. Update `_save_applications()` to insert/update database
4. Add database connection configuration

Suggested databases:
- **PostgreSQL** - Best for structured data
- **MongoDB** - Flexible schema
- **SQLite** - Simple embedded option

## Field Discovery Integration

Applications can now automatically discover and configure fields:

### Discovery Sources:
1. **Runtime Payloads** - Capture actual API requests/responses
2. **OpenAPI/Swagger** - Parse API specifications
3. **Database Schema** - Scan PostgreSQL/MongoDB schemas

### Auto-Detection:
- 🔒 Passwords and secrets
- 👤 PII (email, phone, SSN, name)
- 💳 Payment data (card numbers, CVV)
- 🌐 URLs and endpoints
- 📊 Data types and formats

### Suggested Configurations:
- Passwords → AES-256-GCM (server-side)
- PII → ChaCha20-Poly1305 (end-to-end)
- Payment → AES-256-GCM (end-to-end)
- Regular data → No encryption (configurable)

## Testing

### Create a New Application:
1. Go to dashboard
2. Click "Create Application"
3. Fill in details (3 steps)
4. Enable auto-discovery (recommended)
5. Submit and wait for scanning

### Verify Persistence:
```bash
# Create an application
# Restart the server
cd backend && pkill -f "python run.py" && ./start.sh

# Applications should still be there!
curl http://localhost:5001/api/applications
```

### Check Storage Files:
```bash
cat backend/data/applications.json
cat backend/data/credentials.json
```

## Security Notes

⚠️ **Current Implementation (POC)**:
- Credentials stored in plain text JSON
- No encryption at rest
- Simple file-based storage

🔒 **Production Recommendations**:
- Encrypt credentials before storing
- Use environment variables for sensitive data
- Implement proper access controls
- Use database with encryption at rest
- Add audit logging
- Implement key rotation

## Summary

✅ Applications now persist across server restarts
✅ No configuration files needed (everything discovered automatically)
✅ Automatic field discovery and encryption suggestions
✅ Clean separation of application data and credentials
✅ Easy to backup, restore, and migrate

**Result**: A more robust, user-friendly system that just works! 🎉
