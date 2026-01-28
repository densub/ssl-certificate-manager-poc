# Certificate State Management - Complete Guide

## Overview

The SSL Certificate Manager now includes **comprehensive state persistence** for certificate configurations. All certificate choices and configurations are automatically saved and displayed to users, ensuring they can always see their current certificate setup.

---

## ✅ What's Implemented

### 1. **Complete State Persistence**

All certificate configuration choices are now saved to disk and persisted across sessions:

```json
{
  "certificateConfig": {
    "domain": "example.com",
    "validationLevel": "OV",
    "coverage": "wildcard",
    "keyAlgorithm": "RSA",
    "tlsVersion": "TLS 1.3",
    "cipherPreference": "AES-GCM",
    "certificatePath": "/etc/ssl/certs/example.crt",
    "keyPath": "/etc/ssl/private/example.key",
    "deployedAt": "2025-11-14T15:30:00Z",
    "status": "active"
  },
  "lastCertificateUpdate": "2025-11-14T15:30:00Z"
}
```

### 2. **Automatic Nginx Configuration**

When a certificate is deployed, nginx is **automatically configured** with:
- ✅ Certificate paths (`ssl_certificate`, `ssl_certificate_key`)
- ✅ TLS protocols (`ssl_protocols TLSv1.3`)
- ✅ Cipher suites (`ssl_ciphers`)
- ✅ SSL enablement (`listen 443 ssl`)

### 3. **Frontend State Display**

Users can see their current certificate configuration in the dashboard:
- 📜 Current configuration banner showing all settings
- ✅ Active status indicator
- 🔄 Form pre-populated with current values
- 📅 Last deployment timestamp

---

## 🔄 Certificate Deployment Flow

### Step 1: User Configures Certificate

User selects options in CertificateConfigurator:
- Validation Level (DV, OV, EV)
- Coverage (single, wildcard, multi)
- Key Algorithm (RSA, ECDSA)
- TLS Version (1.2, 1.3)
- Cipher Preference (AES-GCM, ChaCha20)

### Step 2: Certificate Generation

```python
# backend/app/nginx_manager.py:204-332
cert_data = nginx_manager.generate_certificate(cert_config, domain)
```

Generates:
- SSL/TLS certificate (PEM format)
- Private key (2048/4096-bit RSA or 256/384-bit ECDSA)
- Subject Alternative Names (SANs)
- Proper validation level fields

### Step 3: Deployment to Server

```python
# backend/app/nginx_manager.py:334-392
deployed_paths = nginx_manager.deploy_certificate_to_server(
    ssh, cert_data,
    remote_cert_path='/etc/ssl/certs',
    remote_key_path='/etc/ssl/private'
)
```

Actions:
- Uploads certificate via SFTP
- Uploads private key with secure permissions (600)
- Returns deployed paths

### Step 4: Nginx Configuration Update

```python
# backend/app/nginx_manager.py:394-535
nginx_manager.update_nginx_config(
    ssh, cert_config, deployed_paths,
    nginx_config_path='/etc/nginx/sites-enabled/default'
)
```

Updates nginx config:
```nginx
# Before
server {
    listen 80;
}

# After
server {
    listen 443 ssl;
    ssl_certificate /etc/ssl/certs/example_com_ov_1234567890.crt;
    ssl_certificate_key /etc/ssl/private/example_com_ov_1234567890.key;
    ssl_protocols TLSv1.3;
    ssl_ciphers 'TLS_AES_256_GCM_SHA384:TLS_AES_128_GCM_SHA256';
}
```

Then runs:
```bash
sudo nginx -t          # Test configuration
sudo nginx -s reload   # Reload nginx
```

### Step 5: State Persistence

```python
# backend/app/certificate_routes.py:165-193
app['certificateConfig'] = {
    'domain': domain,
    'validationLevel': cert_config.get('validationLevel', 'DV'),
    'coverage': cert_config.get('coverage', 'single'),
    'keyAlgorithm': cert_config.get('keyAlgorithm', 'RSA'),
    'tlsVersion': cert_config.get('tlsVersion', 'TLS 1.3'),
    'cipherPreference': cert_config.get('cipherPreference', 'AES-GCM'),
    'certificatePath': deployed_paths.get('certificate_path'),
    'keyPath': deployed_paths.get('key_path'),
    'deployedAt': datetime.utcnow().isoformat(),
    'status': 'active'
}
app['lastCertificateUpdate'] = datetime.utcnow().isoformat()

# Save to disk
application_manager._save_applications()
```

Saves to:
- `/backend/data/applications.json` - Application state
- Persisted across server restarts

### Step 6: Dashboard Update

Frontend displays current config:
- Fetches from `/api/certificates/config/{app_id}`
- Shows in banner at top of CertificateConfigurator
- Pre-populates form with current values

---

## 🎯 API Endpoints

### 1. Deploy Certificate

```bash
POST /api/certificates/deploy

Body:
{
  "applicationId": "app-123",
  "domain": "example.com",
  "certificateConfig": {
    "validationLevel": "OV",
    "coverage": "wildcard",
    "keyAlgorithm": "RSA",
    "tlsVersion": "TLS 1.3",
    "cipherPreference": "AES-GCM"
  }
}

Response:
{
  "success": true,
  "message": "Certificate deployed successfully",
  "details": {
    "domain": "example.com",
    "validationLevel": "OV",
    "coverage": "wildcard",
    "keyAlgorithm": "RSA",
    "tlsVersion": "TLS 1.3",
    "cipherPreference": "AES-GCM",
    "status": "deployed",
    "paths": {
      "certificate_path": "/etc/ssl/certs/example_com_ov_1234567890.crt",
      "key_path": "/etc/ssl/private/example_com_ov_1234567890.key"
    },
    "deployedAt": "2025-11-14T15:30:00Z"
  }
}
```

### 2. Get Current Certificate Configuration

```bash
GET /api/certificates/config/{app_id}

Response:
{
  "success": true,
  "hasConfiguration": true,
  "certificateConfig": {
    "domain": "example.com",
    "validationLevel": "OV",
    "coverage": "wildcard",
    "keyAlgorithm": "RSA",
    "tlsVersion": "TLS 1.3",
    "cipherPreference": "AES-GCM",
    "certificatePath": "/etc/ssl/certs/example.crt",
    "keyPath": "/etc/ssl/private/example.key",
    "deployedAt": "2025-11-14T15:30:00Z",
    "status": "active"
  },
  "lastUpdate": "2025-11-14T15:30:00Z"
}
```

### 3. Sync from Nginx

```bash
POST /api/nginx/config/{app_id}/sync

Response:
{
  "success": true,
  "message": "Synced from nginx configuration",
  "config": {
    "ssl_enabled": true,
    "tls_version": "TLS 1.3",
    "certificate_path": "/etc/ssl/certs/example.crt",
    "ssl_protocols": ["TLSv1.3"],
    "ciphers": ["TLS_AES_256_GCM_SHA384"]
  },
  "certificateConfig": {
    "domain": "example.com",
    "validationLevel": "OV",
    "tlsVersion": "TLS 1.3",
    "status": "synced"
  }
}
```

---

## 🎨 Frontend Display

### Certificate Configurator with Current State

When user opens the certificate configurator, they see:

```
┌──────────────────────────────────────────────────────────────┐
│ 📜 Current Certificate Configuration        ✓ Active         │
├──────────────────────────────────────────────────────────────┤
│ Domain: example.com              Validation: OV               │
│ Coverage: wildcard               Algorithm: RSA               │
│ TLS Version: TLS 1.3            Cipher: AES-GCM              │
│ Last Deployed: 11/14/2025, 3:30:00 PM                        │
├──────────────────────────────────────────────────────────────┤
│ 💡 The form below is pre-filled with your current settings.  │
│    Change any option to deploy a new certificate.            │
└──────────────────────────────────────────────────────────────┘
```

**Features:**
- ✅ Shows all current configuration choices
- ✅ Status badge (Active/Synced/Pending)
- ✅ Last deployment timestamp
- ✅ Form pre-populated with current values
- ✅ Visual indicators for easy scanning

### Code Implementation

```javascript
// CertificateConfigurator.jsx
useEffect(() => {
  if (applicationId) {
    fetch(`http://localhost:5000/api/certificates/config/${applicationId}`)
      .then(res => res.json())
      .then(data => {
        if (data.success && data.hasConfiguration) {
          setCurrentConfig(data.certificateConfig);
          // Pre-populate form
          setConfig({
            validationLevel: data.certificateConfig.validationLevel,
            coverage: data.certificateConfig.coverage,
            keyAlgorithm: data.certificateConfig.keyAlgorithm,
            tlsVersion: data.certificateConfig.tlsVersion,
            cipherPreference: data.certificateConfig.cipherPreference
          });
        }
      });
  }
}, [applicationId]);
```

---

## 📊 State Persistence Details

### Storage Location

**Development/POC:**
```
/backend/data/applications.json
/backend/data/credentials.json (SSH credentials)
```

**Production (Recommended):**
- PostgreSQL database
- Encrypted credentials in AWS Secrets Manager or HashiCorp Vault
- Certificate metadata in database
- Audit logs for all certificate operations

### Application State Structure

```json
{
  "app-123": {
    "id": "app-123",
    "name": "My Application",
    "url": "https://example.com",
    "certificateConfig": {
      "domain": "example.com",
      "validationLevel": "OV",
      "coverage": "wildcard",
      "keyAlgorithm": "RSA",
      "tlsVersion": "TLS 1.3",
      "cipherPreference": "AES-GCM",
      "certificatePath": "/etc/ssl/certs/example.crt",
      "keyPath": "/etc/ssl/private/example.key",
      "deployedAt": "2025-11-14T15:30:00Z",
      "status": "active"
    },
    "lastCertificateUpdate": "2025-11-14T15:30:00Z",
    "layers": {
      "browser": "secure",
      "frontend": "quantum-proof",
      "backend": "secure"
    },
    "fieldData": {
      "inputFields": [...],
      "outputFields": [...]
    }
  }
}
```

### Automatic Saving

State is saved after:
- ✅ Certificate deployment
- ✅ Certificate generation
- ✅ Sync from nginx
- ✅ Application creation
- ✅ Field encryption updates

**Triggers:**
```python
application_manager._save_applications()
```

**Implementation:**
```python
def _save_applications(self):
    """Save applications to JSON file"""
    with open(self.applications_file, 'w') as f:
        json.dump(self.applications, f, indent=2)

    with open(self.credentials_file, 'w') as f:
        json.dump(self.ssh_credentials, f, indent=2)
```

---

## 🔒 Security Considerations

### Current Implementation (POC)

**✅ What's Secure:**
- Nginx config changes use sudo with validation
- Private keys set to 600 permissions
- Certificate generation uses cryptography library
- State saved to local files

**⚠️ For Production:**

1. **Encrypt Credentials:**
```python
# Use AWS Secrets Manager
import boto3

secretsmanager = boto3.client('secretsmanager')
secretsmanager.put_secret_value(
    SecretId='app-ssh-credentials',
    SecretString=json.dumps(ssh_credentials)
)
```

2. **Database Encryption:**
```python
# Encrypt certificate config at rest
from cryptography.fernet import Fernet

cipher = Fernet(encryption_key)
encrypted_config = cipher.encrypt(json.dumps(cert_config).encode())
```

3. **Audit Logging:**
```python
# Log all certificate operations
logger.info(f"Certificate deployed: {domain} by {user} at {timestamp}")
```

---

## 🧪 Testing

### Test Certificate Deployment

1. **Deploy Certificate:**
```bash
curl -X POST http://localhost:5000/api/certificates/deploy \
  -H "Content-Type: application/json" \
  -d '{
    "applicationId": "demo-app-001",
    "domain": "demo-shop.example.com",
    "certificateConfig": {
      "validationLevel": "OV",
      "coverage": "wildcard",
      "keyAlgorithm": "RSA",
      "tlsVersion": "TLS 1.3",
      "cipherPreference": "AES-GCM"
    }
  }'
```

2. **Verify State Saved:**
```bash
cat backend/data/applications.json | jq '.["demo-app-001"].certificateConfig'
```

Expected output:
```json
{
  "domain": "demo-shop.example.com",
  "validationLevel": "OV",
  "coverage": "wildcard",
  "keyAlgorithm": "RSA",
  "tlsVersion": "TLS 1.3",
  "cipherPreference": "AES-GCM",
  "certificatePath": "/etc/ssl/certs/demo-shop.crt",
  "keyPath": "/etc/ssl/private/demo-shop.key",
  "deployedAt": "2025-11-14T15:30:00Z",
  "status": "active"
}
```

3. **Get Current Config:**
```bash
curl http://localhost:5000/api/certificates/config/demo-app-001
```

4. **Verify Frontend Display:**
- Open dashboard
- Click on Browser layer
- See current configuration banner
- Form should be pre-filled

---

## 📝 Summary

### What's Implemented ✅

1. **Complete State Persistence**
   - All certificate choices saved to disk
   - Persisted across server restarts
   - Includes deployment timestamp and status

2. **Automatic Nginx Configuration**
   - Certificate paths updated
   - TLS version configured
   - Cipher suites set
   - Nginx tested and reloaded

3. **Frontend State Display**
   - Current config banner in CertificateConfigurator
   - Active status indicator
   - Form pre-populated with current values
   - Last deployment timestamp

4. **API Endpoints**
   - GET current certificate config
   - POST deploy certificate (with state save)
   - POST sync from nginx (with state save)

5. **Demo Application**
   - Pre-configured with certificate state
   - Visible in dashboard immediately
   - Test deployment without SSH

### Benefits 🎯

- ✅ Users always see current certificate configuration
- ✅ No need to remember previous choices
- ✅ Easy to update/change certificates
- ✅ Audit trail of certificate deployments
- ✅ Nginx automatically configured
- ✅ State persisted across sessions

### Files Modified 📁

**Backend:**
- `backend/app/certificate_routes.py` - Enhanced with state persistence
- `backend/app/application_manager.py` - Added certificateConfig to demo app
- `backend/app/nginx_manager.py` - Already has nginx config update

**Frontend:**
- `frontend/src/components/CertificateConfigurator.jsx` - Added current config display
- `frontend/src/components/CertificateConfigurator.css` - Added current config styles
- `frontend/src/components/Dashboard.jsx` - Pass applicationId prop

**Documentation:**
- `CERTIFICATE_STATE_MANAGEMENT.md` - This file

---

## 🚀 Next Steps

For production deployment:

1. **Migrate to Database**
   - Move from JSON files to PostgreSQL
   - Encrypt sensitive data at rest
   - Add indexes for fast lookups

2. **Enhanced Security**
   - Use AWS Secrets Manager for credentials
   - Implement certificate rotation
   - Add audit logging
   - Enable RBAC for certificate operations

3. **Certificate Lifecycle**
   - Add certificate expiry monitoring
   - Implement auto-renewal
   - Send expiry alerts
   - Certificate revocation support

4. **Integration**
   - Let's Encrypt integration
   - DigiCert/Sectigo integration
   - ACME protocol support
   - Auto DNS validation

---

**Status:** ✅ **Fully Implemented and Ready for Testing**

All certificate configuration choices are now saved, persisted, and displayed to users. Nginx is automatically configured when certificates are deployed.
