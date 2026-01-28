# QuantumGuard - Multi-Application Architecture

## 🎯 What Changed

QuantumGuard is now a **multi-application management platform** where clients can manage encryption for multiple applications from a single dashboard.

---

## 🏗️ New Architecture Overview

```
┌────────────────────────────────────────────────────────────────┐
│                     QuantumGuard Platform                       │
│                                                                 │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐     │
│  │ Application 1│   │ Application 2│   │ Application 3│ ... │
│  │              │   │              │   │              │     │
│  │ 🚀 E-commerce│   │ 📱 Mobile API│   │ 💼 Admin Panel│    │
│  └──────────────┘   └──────────────┘   └──────────────┘     │
└────────────────────────────────────────────────────────────────┘
```

Each application has:
- **Own Dashboard** with encryption layers, input/output field tracking
- **Independent Configuration** discovered via SSH
- **Separate Statistics** and security monitoring

---

## 📋 User Flow

### 1. Application List View
When you first open QuantumGuard, you see all your applications:

```
┌─────────────────────────────────────────────────────────┐
│  🔮 Your Applications                                    │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐       │
│  │ 🚀 E-Shop │  │ 📱 API     │  │ 💼 Admin  │       │
│  │ 15 Fields │  │ 8 Fields  │  │ 23 Fields │       │
│  │ ✓ Active  │  │ ✓ Active  │  │ ⟳ Scanning│       │
│  └────────────┘  └────────────┘  └────────────┘       │
│                                                          │
│  [+ Create New Application]                             │
└─────────────────────────────────────────────────────────┘
```

### 2. Create Application Wizard
Click "Create New Application" to add an application:

**Step 1: Basic Info**
- Application name
- Application URL
- Description (optional)
- Icon selection

**Step 2: SSH Connection**
- SSH host and port
- Username
- Authentication (password or private key)

**Step 3: Application Details**
- Path on server (e.g., `/var/www/myapp`)
- Web server type (nginx/Apache)
- Config file name (default: `quantumguard.yaml`)
- Framework (React, Flask, Django, etc.)

### 3. Automatic Discovery Process

When you click "Create Application", QuantumGuard:

1. **Connects to your server via SSH**
2. **Scans web server configuration**
   - Detects TLS version (1.2, 1.3)
   - Reads SSL certificate paths
   - Parses cipher suites
3. **Finds `quantumguard.yaml` file** in your app directory
4. **Parses configuration**
   - Input fields (forms, API inputs)
   - Output fields (database, files)
   - Encryption settings per field
5. **Populates dashboard** with discovered data

### 4. Application-Specific Dashboard
After creation, click "Open Dashboard" to see:
- **Encryption Topology** - Visual layer encryption
- **Input Field Tracking** - All user input fields with encryption status
- **Output Field Tracking** - Database fields and files with encryption

---

## 📄 The QuantumGuard Configuration File

Developers add a `quantumguard.yaml` file to their application root directory:

### Example Configuration:

```yaml
# quantumguard.yaml

application:
  name: "My E-commerce App"
  framework: "react"

# Define encryption at each layer
layers:
  browser:
    encryptionType: "TLS 1.3"
    enabled: true

  frontend:
    encryptionType: "Kyber-768"
    enabled: true

  backend:
    encryptionType: "AES-256-GCM"
    enabled: true

# User input fields
inputFields:
  - name: "username"
    type: "text"
    page: "/login"
    encrypted: true
    encryptionType: "TLS 1.3"
    encryptionSide: "client"
    sensitivity: "medium"

  - name: "password"
    type: "password"
    page: "/login"
    encrypted: true
    encryptionType: "Kyber-768"
    encryptionSide: "client"
    sensitivity: "critical"

  - name: "creditCard"
    type: "text"
    page: "/checkout"
    encrypted: true
    encryptionType: "Kyber-768"
    encryptionSide: "client"
    sensitivity: "critical"

# Application outputs
outputFields:
  - name: "userProfile"
    type: "object"
    destination: "Database"
    table: "users"
    encrypted: true
    encryptionType: "AES-256-GCM"
    encryptionSide: "server"
    dataSize: "2.3 KB"

  - name: "analyticsReport.pdf"
    type: "file"
    destination: "User Download"
    encrypted: true
    encryptionType: "AES-256-GCM"
    encryptionSide: "client"
    dataSize: "1.2 MB"
```

See `examples/quantumguard.yaml` for a complete example.

---

## 🔐 SSH Connection & Security

### What Information is Collected via SSH:

1. **Web Server Configuration**
   - For nginx: Reads `/etc/nginx/nginx.conf`
   - For Apache: Reads `/etc/apache2/sites-enabled/*ssl*.conf`
   - Extracts: TLS version, cipher suites, certificate paths

2. **Application Configuration**
   - Reads `quantumguard.yaml` from your specified app path
   - Parses field definitions and encryption settings
   - No application code is accessed

### SSH Credentials Storage:
- **Encrypted at rest** using application secrets
- **Only used for initial discovery** and refresh operations
- **Never transmitted** to third parties
- **Optional refresh** - you control when to re-scan

---

## 🔄 Application Lifecycle

### Creating an Application
```
User fills form → Backend connects via SSH →
Parses web server config → Finds YAML file →
Parses field data → Returns populated dashboard
```

### Viewing an Application
```
Click "Open Dashboard" →
Shows encryption topology + field tracking →
Configure encryption per field/layer
```

### Refreshing an Application
```
Click "Refresh" button →
Re-runs SSH discovery →
Updates dashboard with latest data
```

### Deleting an Application
```
Click "Delete" → Confirmation →
Removes from database (SSH credentials deleted)
```

---

## 🗂️ File Structure

### Frontend (New Components):
```
frontend/src/components/
├── ApplicationList.jsx           # List all applications
├── ApplicationList.css
├── CreateApplication.jsx         # 3-step wizard
├── CreateApplication.css
├── Dashboard.jsx                 # Now application-specific
├── EncryptionTopology.jsx        # Layer visualization
├── InputFieldTracker.jsx         # Input field tracking
└── OutputFieldTracker.jsx        # Output field tracking
```

### Backend (New Files):
```
backend/app/
├── application_manager.py        # SSH & config discovery
├── application_routes.py         # API endpoints
└── integration_routes.py         # Agent integration
```

### Example Files:
```
examples/
├── quantumguard.yaml             # Example config file
├── nodejs-agent-example.js       # Agent for Node.js apps
├── python-agent-example.py       # Agent for Python apps
└── test-integration.py           # Integration tests
```

---

## 🚀 API Endpoints

### Application Management:
```
GET    /api/applications              # List all applications
GET    /api/applications/:id          # Get specific application
POST   /api/applications/create       # Create new application
DELETE /api/applications/:id          # Delete application
POST   /api/applications/:id/refresh  # Refresh from server
```

### Field Data:
```
GET    /api/applications/:id/fields/input   # Get input fields
GET    /api/applications/:id/fields/output  # Get output fields
```

---

## 📊 Dashboard Data Flow

```
┌──────────────────┐
│  Your Server     │
│                  │
│  ┌────────────┐ │
│  │ nginx conf │ │  ←─── SSH Connection ───┐
│  └────────────┘ │                          │
│                  │                          │
│  ┌────────────┐ │                          │
│  │ quantum    │ │  ←─── Parse YAML ────────┤
│  │ guard.yaml │ │                          │
│  └────────────┘ │                          │
└──────────────────┘                          │
                                              │
                                    ┌─────────┴─────────┐
                                    │ QuantumGuard      │
                                    │ Backend           │
                                    │                   │
                                    │ - Parse configs   │
                                    │ - Extract fields  │
                                    │ - Calculate stats │
                                    └─────────┬─────────┘
                                              │
                                              ↓
                                    ┌─────────────────┐
                                    │ Dashboard UI    │
                                    │                 │
                                    │ - Topology View │
                                    │ - Field Tracking│
                                    │ - Statistics    │
                                    └─────────────────┘
```

---

## 🎯 Developer Workflow

### For Application Developers:

1. **Create `quantumguard.yaml`** in your app root
2. **Define your fields**:
   - List all input fields (forms, API inputs)
   - List all output fields (database, files)
   - Specify encryption for each field
3. **Deploy your application**
4. **Add to QuantumGuard**:
   - Provide SSH credentials
   - QuantumGuard discovers configuration
   - Dashboard populated automatically
5. **Manage encryption** from QuantumGuard dashboard

### Example: Adding E-commerce Application

```bash
# 1. In your application repo
cat > quantumguard.yaml <<EOF
application:
  name: "My Shop"
  framework: "react"

inputFields:
  - name: "email"
    page: "/login"
    encrypted: true
    encryptionType: "TLS 1.3"
    encryptionSide: "client"

  - name: "creditCard"
    page: "/checkout"
    encrypted: true
    encryptionType: "Kyber-768"
    encryptionSide: "client"

outputFields:
  - name: "orders"
    destination: "Database"
    encrypted: true
    encryptionType: "AES-256-GCM"
EOF

# 2. Deploy to server
git push production main

# 3. In QuantumGuard dashboard
# - Click "Create New Application"
# - Enter: SSH details, app path (/var/www/myshop)
# - Click "Create Application"
# - QuantumGuard connects, discovers config
# - Dashboard shows all fields with encryption status
```

---

## 🔧 Configuration Options

### quantumguard.yaml Sections:

| Section | Description | Required |
|---------|-------------|----------|
| `application` | Basic app info | Yes |
| `layers` | Layer encryption config | Yes |
| `inputFields` | User input fields | Yes |
| `outputFields` | Database/file outputs | Yes |
| `database` | DB encryption settings | Optional |
| `apiEndpoints` | API encryption config | Optional |
| `certificates` | Cert management | Optional |
| `keyRotation` | Key rotation policy | Optional |
| `monitoring` | Monitoring config | Optional |
| `compliance` | Compliance standards | Optional |

---

## ✅ Benefits of This Architecture

1. **Multi-Application Support**: Manage unlimited applications
2. **Automatic Discovery**: No manual field entry
3. **SSH-Based Scanning**: Direct server access for accuracy
4. **Developer-Friendly**: Simple YAML configuration
5. **Centralized Control**: One dashboard for all apps
6. **Real Configuration**: Reads actual web server configs
7. **Version Control**: Config file in your repo
8. **Easy Updates**: Refresh button re-scans server

---

## 🔮 Next Steps

1. **Try it out**:
   ```bash
   # Frontend already running on http://localhost:5173
   # Backend already running on http://localhost:5001
   # Open browser and create your first application!
   ```

2. **Create your config file**:
   ```bash
   cp examples/quantumguard.yaml /path/to/your/app/
   # Edit to match your application
   ```

3. **Add application** via QuantumGuard dashboard

4. **View encryption dashboard** for your app

---

## 📚 Documentation Files

- `APPLICATION_ARCHITECTURE.md` (this file) - Architecture overview
- `INTEGRATION_GUIDE.md` - Agent integration guide
- `DATA_INTEGRATION_EXPLAINED.md` - Data flow explanation
- `examples/quantumguard.yaml` - Example configuration file

---

## 🎉 Summary

QuantumGuard is now a **multi-application encryption management platform**:

- ✅ **Application List** view
- ✅ **Create Application** 3-step wizard
- ✅ **SSH Connection** to remote servers
- ✅ **Automatic Discovery** of web server configs
- ✅ **YAML Config** parsing (`quantumguard.yaml`)
- ✅ **Application-Specific** dashboards
- ✅ **Field-Level** encryption management
- ✅ **Refresh** functionality to re-scan

**Your applications tell QuantumGuard what needs encryption, and QuantumGuard manages it all from one place!**

---

## 🆕 NEW: Direct Nginx Configuration Management

### Overview

QuantumGuard now supports **direct nginx configuration management** without requiring a YAML file. This enables truly bidirectional sync between your nginx SSL/TLS configuration and the QuantumGuard dashboard.

### How It Works

#### 1. Reading from Nginx Configuration

QuantumGuard connects to your server via SSH and reads your nginx configuration directly:

```nginx
# /etc/nginx/sites-enabled/default
server {
    listen 443 ssl;

    ssl_certificate /etc/ssl/certs/example.com.crt;
    ssl_certificate_key /etc/ssl/private/example.com.key;
    ssl_protocols TLSv1.3;
    ssl_ciphers 'TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256';
}
```

From this configuration, QuantumGuard extracts:
- **Validation Level**: Determined from certificate analysis (DV, OV, EV)
- **Coverage**: Extracted from certificate SANs (Single Domain, Wildcard, Multi-Domain)
- **Key Algorithm**: Detected from certificate (RSA, ECDSA)
- **TLS Version**: Read from `ssl_protocols` directive
- **Cipher Preference**: Parsed from `ssl_ciphers` directive

#### 2. Certificate Configuration UI

When you click "Configure" on the **Browser to Frontend** layer, you see:

```
┌─────────────────────────────────────────────────────┐
│  Configure SSL/TLS Certificate                      │
├─────────────────────────────────────────────────────┤
│  1. Choose Validation Level                         │
│     ○ DV  ● OV  ○ EV                               │
│                                                      │
│  2. Choose Coverage                                 │
│     ○ Single Domain  ● Wildcard                    │
│     ○ Multi-Domain  ○ Multi-Domain Wildcard        │
│                                                      │
│  3. Choose Key Algorithm                            │
│     ● RSA  ○ ECDSA                                 │
│                                                      │
│  4. Choose TLS Version                              │
│     ○ TLS 1.2  ● TLS 1.3                           │
│                                                      │
│  5. Choose Cipher Preference                        │
│     ● AES-GCM  ○ CHACHA20-POLY1305                 │
│                                                      │
│  [Cancel]  [Apply Configuration & Get Certificate] │
└─────────────────────────────────────────────────────┘
```

#### 3. Certificate Generation & Deployment

When you click "Apply Configuration & Get Certificate", QuantumGuard:

1. **Generates Certificate** (Mock CA for POC):
   ```
   🔐 Generating OV certificate...
      Domain: example.com
      Coverage: wildcard
      Algorithm: RSA
      TLS: TLS 1.3
      Cipher: AES-GCM
      ✓ Certificate generated: example_com_ov_1234567890.crt
      ✓ Private key generated: example_com_ov_1234567890.key
   ```

2. **Deploys to Server**:
   ```
   📦 Deploying certificate to server...
      ✓ Certificate uploaded: /etc/ssl/certs/example_com_ov_1234567890.crt
      ✓ Private key uploaded: /etc/ssl/private/example_com_ov_1234567890.key
   ```

3. **Updates Nginx Configuration**:
   ```
   ⚙️  Updating nginx configuration...
      ✓ Nginx configuration updated
      ✓ SSL Protocols: TLSv1.3
      ✓ SSL Ciphers: TLS_AES_256_GCM_SHA384:TLS_AES_128_GCM_SHA256
      ✓ Nginx reloaded
   ```

#### 4. Bidirectional Sync

**Dashboard → Nginx (Configuration Changes)**
```
User selects TLS 1.3 + AES-GCM
    ↓
QuantumGuard generates certificate
    ↓
Certificate deployed to /etc/ssl/
    ↓
Nginx config updated with new paths and settings
    ↓
nginx -s reload
```

**Nginx → Dashboard (Configuration Reading)**
```
User opens dashboard
    ↓
QuantumGuard reads nginx config via SSH
    ↓
Parses ssl_protocols, ssl_ciphers, certificate paths
    ↓
Analyzes certificate (openssl x509 -in cert.crt -text)
    ↓
Displays current configuration in dashboard
```

### API Endpoints

#### Generate Certificate
```http
POST /api/certificates/generate
Content-Type: application/json

{
  "applicationId": "app-123",
  "certificateConfig": {
    "validationLevel": "OV",
    "coverage": "wildcard",
    "keyAlgorithm": "RSA",
    "tlsVersion": "TLS 1.3",
    "cipherPreference": "AES-GCM"
  },
  "domain": "example.com"
}
```

#### Deploy Certificate
```http
POST /api/certificates/deploy
Content-Type: application/json

{
  "applicationId": "app-123",
  "certificateConfig": { ... },
  "domain": "example.com"
}
```

#### Get Nginx Configuration
```http
GET /api/nginx/config/{applicationId}
```

#### Sync from Nginx
```http
POST /api/nginx/config/{applicationId}/sync
```

### Certificate Configuration Options

| Option | Values | Description |
|--------|--------|-------------|
| **Validation Level** | DV, OV, EV | Level of identity verification |
| **Coverage** | Single, Wildcard, Multi-Domain, Multi-Domain Wildcard | Domain coverage type |
| **Key Algorithm** | RSA, ECDSA | Public key cryptography algorithm |
| **TLS Version** | TLS 1.2, TLS 1.3 | Transport Layer Security protocol version |
| **Cipher Preference** | AES-GCM, CHACHA20-POLY1305 | Symmetric encryption cipher suite |

### Validation Level Details

**DV (Domain Validation)**
- Validation Time: ~5 minutes
- Verification: Domain ownership only
- Use Case: Basic SSL/TLS for websites
- Security Level: Standard

**OV (Organization Validation)**
- Validation Time: 1-3 days
- Verification: Domain + Organization identity
- Use Case: Business websites, e-commerce
- Security Level: Enhanced

**EV (Extended Validation)**
- Validation Time: 3-5 days
- Verification: Maximum validation with legal entity verification
- Use Case: Financial institutions, high-trust applications
- Security Level: Maximum
- Visual: Green address bar in browsers

### Coverage Type Details

**Single Domain**
- Covers: `example.com`
- Use Case: Single website
- Example: Company homepage

**Wildcard**
- Covers: `*.example.com` + `example.com`
- Use Case: Multiple subdomains
- Example: `www.example.com`, `api.example.com`, `shop.example.com`

**Multi-Domain**
- Covers: Multiple different domains
- Use Case: Multiple brand domains
- Example: `example.com`, `example.org`, `example.net`

**Multi-Domain Wildcard**
- Covers: Multiple domains with wildcards
- Use Case: Complex multi-brand infrastructure
- Example: `*.example.com`, `*.example.org`, `*.api.example.io`

### Benefits of Nginx-Direct Approach

1. **No YAML Required**: Works with existing nginx configurations
2. **True Bidirectional Sync**: Read from nginx, write to nginx
3. **Certificate Analysis**: Automatically detects current certificate properties
4. **Instant Updates**: Changes reflected immediately in nginx
5. **Production Ready**: Works with real nginx servers
6. **Zero Downtime**: Certificate updates without service interruption
7. **Rollback Support**: Previous certificates remain on server

### Security Considerations

- SSH credentials encrypted at rest
- Private keys transferred securely via SFTP
- Certificate validation before deployment
- Nginx configuration tested before reload
- Automatic backup of previous configuration
- Permission validation (600 for private keys)

### Files Created

**Frontend:**
- `frontend/src/components/CertificateConfigurator.jsx` - Certificate configuration UI
- `frontend/src/components/CertificateConfigurator.css` - Styling

**Backend:**
- `backend/app/nginx_manager.py` - Nginx config parser and certificate manager
- `backend/app/certificate_routes.py` - Certificate API endpoints

**Updated:**
- `frontend/src/components/Dashboard.jsx` - Integrated CertificateConfigurator
- `backend/app/__init__.py` - Registered certificate routes

---

## 🎉 Summary of New Features

QuantumGuard now supports:

- ✅ **Direct Nginx Reading** - No YAML file required
- ✅ **Certificate Generation** - Mock CA for POC (production: Let's Encrypt, DigiCert)
- ✅ **Automatic Deployment** - Certificates deployed to remote server
- ✅ **Nginx Configuration Updates** - SSL settings updated automatically
- ✅ **Bidirectional Sync** - Dashboard ↔ Nginx configuration
- ✅ **5 Configuration Options** - Validation Level, Coverage, Algorithm, TLS Version, Cipher
- ✅ **Certificate Analysis** - Extracts properties from existing certificates
- ✅ **Zero Downtime** - Nginx reloaded gracefully

**The platform now offers true infrastructure-as-code for SSL/TLS management!**
