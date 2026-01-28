# QuantumGuard Integration Guide

## Overview
This guide explains how to integrate your application with QuantumGuard to enable automatic field discovery, encryption management, and bidirectional configuration changes.

## Architecture

```
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│  Your Application│ ◄────► │  QuantumGuard    │ ◄────► │  Config Manager │
│  (Target App)   │         │  Dashboard       │         │  (Agent)        │
└─────────────────┘         └──────────────────┘         └─────────────────┘
```

## Integration Methods

### Method 1: Agent-Based Integration (Recommended)
Install a lightweight agent in your application that:
- Discovers fields automatically by analyzing code
- Reports field metadata to QuantumGuard dashboard
- Applies encryption configuration changes

### Method 2: SDK Integration
Include QuantumGuard SDK in your application for programmatic control.

### Method 3: API Integration
Use REST APIs for manual field registration and configuration.

---

## 1. Field Discovery

### What Information Your Application Needs to Send:

#### Input Fields:
```json
{
  "type": "input_field",
  "fieldName": "email",
  "fieldType": "email",
  "location": {
    "page": "/signup",
    "component": "SignupForm",
    "framework": "React"
  },
  "sensitivity": "medium",
  "currentEncryption": {
    "enabled": true,
    "type": "TLS 1.2",
    "side": "server"
  },
  "metadata": {
    "required": true,
    "validation": "email",
    "maxLength": 255
  }
}
```

#### Output Fields:
```json
{
  "type": "output_field",
  "fieldName": "userProfile",
  "fieldType": "object",
  "destination": {
    "type": "database",
    "table": "users",
    "column": "profile_data"
  },
  "dataFlow": "backend_to_database",
  "sensitivity": "high",
  "currentEncryption": {
    "enabled": true,
    "type": "AES-256-GCM",
    "side": "server"
  },
  "estimatedSize": "2.3 KB",
  "frequency": "on_save"
}
```

#### File Output Fields:
```json
{
  "type": "output_field",
  "fieldName": "monthlyReport.pdf",
  "fieldType": "file",
  "destination": {
    "type": "user_download",
    "endpoint": "/api/reports/download"
  },
  "dataFlow": "backend_to_client",
  "sensitivity": "high",
  "currentEncryption": {
    "enabled": false,
    "type": null,
    "side": null
  },
  "estimatedSize": "1.5 MB",
  "frequency": "monthly"
}
```

---

## 2. API Endpoints

### Dashboard API (receives data from your application):

#### Register/Update Fields
```http
POST /api/fields/register
Content-Type: application/json
Authorization: Bearer <api-key>

{
  "applicationId": "myapp-prod",
  "fields": [
    {
      "fieldName": "password",
      "fieldType": "password",
      "location": { "page": "/login" },
      "currentEncryption": { "enabled": true, "type": "TLS 1.3", "side": "client" }
    }
  ]
}
```

#### Report Field Usage Statistics
```http
POST /api/fields/statistics
Content-Type: application/json
Authorization: Bearer <api-key>

{
  "applicationId": "myapp-prod",
  "timestamp": "2025-11-13T10:30:00Z",
  "statistics": {
    "totalFields": 15,
    "encryptedFields": 12,
    "unencryptedFields": 3,
    "dataTransferred": "45.2 MB"
  }
}
```

### Configuration API (your application receives changes from dashboard):

#### Webhook for Configuration Changes
```http
POST https://your-app.com/api/quantumguard/config-update
Content-Type: application/json
X-QuantumGuard-Signature: <hmac-signature>

{
  "changeId": "change-12345",
  "timestamp": "2025-11-13T10:30:00Z",
  "changes": [
    {
      "fieldName": "creditCard",
      "action": "update_encryption",
      "newConfig": {
        "encryptionType": "Kyber-768",
        "encryptionSide": "client",
        "keyRotation": "30d"
      }
    }
  ]
}
```

Your application should respond:
```json
{
  "status": "accepted",
  "changeId": "change-12345",
  "appliedAt": "2025-11-13T10:30:05Z",
  "results": [
    {
      "fieldName": "creditCard",
      "status": "applied",
      "message": "Encryption updated successfully"
    }
  ]
}
```

---

## 3. Agent Installation

### Node.js/React Application Example:

```javascript
// Install: npm install @quantumguard/agent

import QuantumGuardAgent from '@quantumguard/agent';

// Initialize agent
const agent = new QuantumGuardAgent({
  apiKey: process.env.QUANTUMGUARD_API_KEY,
  applicationId: 'myapp-prod',
  dashboardUrl: 'http://localhost:5001',
  autoDiscover: true,
  webhookEndpoint: '/api/quantumguard/config-update'
});

// Auto-discover fields in React components
agent.discoverReactFields({
  scanPaths: ['./src/components', './src/pages'],
  excludePaths: ['./src/components/tests']
});

// Auto-discover backend fields
agent.discoverBackendFields({
  databaseModels: ['./models'],
  apiEndpoints: ['./routes']
});

// Start agent
agent.start();
```

### Python/Flask Application Example:

```python
# Install: pip install quantumguard-agent

from quantumguard import QuantumGuardAgent

# Initialize agent
agent = QuantumGuardAgent(
    api_key=os.getenv('QUANTUMGUARD_API_KEY'),
    application_id='myapp-prod',
    dashboard_url='http://localhost:5001',
    auto_discover=True
)

# Register webhook route
@app.route('/api/quantumguard/config-update', methods=['POST'])
def handle_quantumguard_config():
    return agent.handle_config_update(request)

# Auto-discover database fields
agent.discover_sqlalchemy_models(db.Model)

# Auto-discover API endpoints
agent.discover_flask_routes(app)

# Start monitoring
agent.start()
```

---

## 4. Manual Field Registration (SDK)

If auto-discovery doesn't work for your use case:

```javascript
// Register input field manually
agent.registerField({
  type: 'input',
  fieldName: 'customField',
  fieldType: 'text',
  location: { page: '/custom-form' },
  encryptionConfig: {
    enabled: true,
    type: 'TLS 1.3',
    side: 'client'
  }
});

// Register output field manually
agent.registerField({
  type: 'output',
  fieldName: 'exportData.csv',
  fieldType: 'file',
  destination: { type: 'user_download', endpoint: '/api/export' },
  encryptionConfig: {
    enabled: true,
    type: 'AES-256-GCM',
    side: 'server'
  }
});
```

---

## 5. Configuration Change Handlers

### Implementing the Webhook Handler:

```javascript
// Express/Node.js example
app.post('/api/quantumguard/config-update', async (req, res) => {
  const { changeId, changes } = req.body;

  // Verify signature
  if (!agent.verifyWebhookSignature(req)) {
    return res.status(401).json({ error: 'Invalid signature' });
  }

  const results = [];

  for (const change of changes) {
    try {
      switch (change.action) {
        case 'update_encryption':
          await updateFieldEncryption(
            change.fieldName,
            change.newConfig
          );
          results.push({
            fieldName: change.fieldName,
            status: 'applied',
            message: 'Encryption updated'
          });
          break;

        case 'enable_encryption':
          await enableFieldEncryption(
            change.fieldName,
            change.newConfig
          );
          results.push({
            fieldName: change.fieldName,
            status: 'applied',
            message: 'Encryption enabled'
          });
          break;

        case 'disable_encryption':
          await disableFieldEncryption(change.fieldName);
          results.push({
            fieldName: change.fieldName,
            status: 'applied',
            message: 'Encryption disabled'
          });
          break;
      }
    } catch (error) {
      results.push({
        fieldName: change.fieldName,
        status: 'failed',
        message: error.message
      });
    }
  }

  res.json({
    status: 'completed',
    changeId,
    appliedAt: new Date().toISOString(),
    results
  });
});
```

---

## 6. Encryption Implementation Examples

### Client-Side Encryption (Browser):

```javascript
import { QuantumGuardCrypto } from '@quantumguard/crypto';

// Initialize client-side encryption
const crypto = new QuantumGuardCrypto({
  encryptionType: 'Kyber-768',
  publicKey: agent.getPublicKey()
});

// Encrypt field before sending
const encryptedValue = await crypto.encrypt(formData.password);

// Send encrypted data
await fetch('/api/auth/login', {
  method: 'POST',
  body: JSON.stringify({
    username: formData.username,
    password: encryptedValue // encrypted on client
  })
});
```

### Server-Side Encryption (Backend):

```python
from quantumguard.crypto import QuantumGuardCrypto

# Initialize server-side encryption
crypto = QuantumGuardCrypto(
    encryption_type='AES-256-GCM',
    key=os.getenv('ENCRYPTION_KEY')
)

# Encrypt before saving to database
encrypted_profile = crypto.encrypt(user_profile_data)
db.session.add(User(profile=encrypted_profile))
db.session.commit()
```

---

## 7. Layer Configuration

### Browser to Frontend (TLS):
Configured at web server level (nginx/Apache). Agent generates configuration files.

### Frontend to Backend (TLS/Kyber):
Configured via HTTPS certificates or quantum-safe tunnels. Agent manages certificate rotation.

### Backend to Database (AES):
Configured via database encryption libraries. Agent injects encryption middleware.

---

## 8. Security Considerations

1. **API Key Management**: Store QuantumGuard API keys securely (environment variables, secrets manager)
2. **Webhook Signatures**: Always verify webhook signatures using HMAC-SHA256
3. **Encryption Keys**: Never expose encryption keys in logs or error messages
4. **Key Rotation**: Implement automatic key rotation (recommended: 30-90 days)
5. **Audit Logging**: Log all configuration changes for compliance

---

## 9. Deployment Checklist

- [ ] Install QuantumGuard Agent in your application
- [ ] Configure API key and application ID
- [ ] Set up webhook endpoint for configuration changes
- [ ] Run field discovery scan
- [ ] Verify fields appear in dashboard
- [ ] Test encryption configuration change from dashboard
- [ ] Verify change is applied in your application
- [ ] Set up monitoring and alerting
- [ ] Configure key rotation policies
- [ ] Review security audit logs

---

## 10. Troubleshooting

### Fields Not Appearing in Dashboard:
- Check agent logs for discovery errors
- Verify API key is valid
- Ensure network connectivity to dashboard
- Check firewall rules

### Configuration Changes Not Applied:
- Verify webhook endpoint is accessible
- Check webhook signature validation
- Review application logs for errors
- Ensure change handler is implemented

### Encryption Failures:
- Verify encryption libraries are installed
- Check encryption key configuration
- Review crypto module logs
- Ensure key format matches encryption type

---

## Support

For integration support, contact: support@quantumguard.io
Documentation: https://docs.quantumguard.io
GitHub: https://github.com/quantumguard/agent
