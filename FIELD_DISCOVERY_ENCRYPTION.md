# Field Discovery and Dynamic Encryption System

## Overview

The Field Discovery and Dynamic Encryption system allows you to:
1. **Automatically discover** fields from APIs, databases, and runtime payloads
2. **Configure encryption** for discovered fields without hardcoding
3. **Dynamically encrypt/decrypt** data based on database-stored configurations
4. **Manage encryption** through a user-friendly dashboard

## Architecture

```
┌─────────────────┐
│   Dashboard UI  │ ← Configure encryption per field
└────────┬────────┘
         │
┌────────▼────────────────────────────────────────┐
│         Field Configuration Database            │
│  (stores what fields to encrypt and how)        │
└────────┬────────────────────────────────────────┘
         │
┌────────▼────────────────────────────────────────┐
│         Dynamic Encryption Engine               │
│  (encrypts/decrypts based on configuration)     │
└────────┬────────────────────────────────────────┘
         │
┌────────▼────────────────────────────────────────┐
│    Application APIs / Database                  │
└─────────────────────────────────────────────────┘
```

## Components

### Backend Components

1. **models.py** - Database models for field configurations
   - `FieldConfigurationStore` - In-memory storage (POC)
   - `EncryptionType`, `EncryptionMethod` enums
   - Production-ready SQLAlchemy models (commented)

2. **discovery.py** - Field discovery mechanisms
   - `APIDiscovery` - Discovers fields from APIs
     - OpenAPI/Swagger specs
     - Flask app routes
     - Runtime request/response payloads
   - `DatabaseDiscovery` - Discovers fields from databases
     - PostgreSQL schemas
     - MongoDB collections
     - SQLAlchemy models

3. **encryption_engine.py** - Dynamic encryption engine
   - `KeyManager` - Manages encryption keys
   - `EncryptionEngine` - Encrypts/decrypts based on config
   - Supports: AES-256-GCM, AES-256-CBC, ChaCha20-Poly1305, RSA
   - `EncryptionMiddleware` - Request/response interceptor

4. **field_routes.py** - Flask API endpoints
   - `/api/fields/discover` - Discover fields
   - `/api/fields/discovered` - Get discovered fields
   - `/api/fields/config` - Configure field encryption
   - `/api/fields/encrypt` - Encrypt payload
   - `/api/fields/decrypt` - Decrypt payload
   - `/api/fields/bulk-configure` - Bulk configuration

### Frontend Components

1. **FieldDiscovery.jsx** - Main discovery and configuration UI
   - Two tabs: Discovered fields & Configured fields
   - Discovery dialog with multiple source options
   - Configuration dialog for encryption settings

2. **encryptionInterceptor.js** - Axios interceptor
   - Automatically encrypts outgoing requests
   - Automatically decrypts incoming responses
   - Based on field configurations from backend

3. **api.js** - Updated with field discovery endpoints

## Usage Guide

### 1. Discover Fields from API Endpoints

**From Runtime Payloads:**

```bash
curl -X POST http://localhost:5001/api/fields/discover \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "app123",
    "source": "runtime_payload",
    "config": {
      "endpoint": "/api/users",
      "method": "POST",
      "payload": {
        "email": "user@example.com",
        "password": "secret123",
        "profile": {
          "name": "John Doe",
          "ssn": "123-45-6789"
        }
      },
      "direction": "request"
    }
  }'
```

**From OpenAPI Spec:**

```bash
curl -X POST http://localhost:5001/api/fields/discover \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "app123",
    "source": "openapi",
    "config": {
      "openapi_spec": { ... }
    }
  }'
```

### 2. Discover Fields from Database

**PostgreSQL:**

```bash
curl -X POST http://localhost:5001/api/fields/discover \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "app123",
    "source": "database_postgresql",
    "config": {
      "connection_string": "postgresql://user:pass@localhost:5432/mydb",
      "schema": "public"
    }
  }'
```

**MongoDB:**

```bash
curl -X POST http://localhost:5001/api/fields/discover \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "app123",
    "source": "database_mongodb",
    "config": {
      "connection_string": "mongodb://localhost:27017",
      "database": "mydb"
    }
  }'
```

### 3. View Discovered Fields

```bash
curl http://localhost:5001/api/fields/discovered?application_id=app123
```

Response:
```json
{
  "count": 5,
  "fields": [
    {
      "id": "abc123",
      "application_id": "app123",
      "field_name": "email",
      "field_path": "user.email",
      "field_type": "input",
      "is_sensitive": true,
      "is_pii": true,
      "source": "request_payload"
    },
    ...
  ]
}
```

### 4. Configure Encryption for a Field

```bash
curl -X POST http://localhost:5001/api/fields/config \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "app123",
    "field_name": "password",
    "field_path": "user.password",
    "field_type": "input",
    "encryption_type": "server_side",
    "encryption_method": "aes_256_gcm",
    "is_sensitive": true
  }'
```

### 5. Bulk Configure Multiple Fields

```bash
curl -X POST http://localhost:5001/api/fields/bulk-configure \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "app123",
    "configurations": [
      {
        "field_name": "email",
        "encryption_type": "client_side",
        "encryption_method": "aes_256_gcm"
      },
      {
        "field_name": "ssn",
        "encryption_type": "end_to_end",
        "encryption_method": "chacha20_poly1305"
      }
    ]
  }'
```

### 6. Encrypt/Decrypt Payloads

**Encrypt:**

```bash
curl -X POST http://localhost:5001/api/fields/encrypt \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "app123",
    "payload": {
      "email": "user@example.com",
      "password": "secret123"
    }
  }'
```

Response:
```json
{
  "application_id": "app123",
  "encrypted_payload": {
    "email": "dGVzdGVuY3J5cHRlZGRhdGE=",
    "password": "YW5vdGhlcmVuY3J5cHRlZHZhbHVl",
    "_encryption_metadata": {
      "email": {"method": "aes_256_gcm", "nonce": "..."},
      "password": {"method": "aes_256_gcm", "nonce": "..."}
    }
  }
}
```

**Decrypt:**

```bash
curl -X POST http://localhost:5001/api/fields/decrypt \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "app123",
    "encrypted_payload": {
      "email": "dGVzdGVuY3J5cHRlZGRhdGE=",
      "_encryption_metadata": { ... }
    }
  }'
```

## Frontend Integration

### Using the FieldDiscovery Component

```jsx
import FieldDiscovery from './components/FieldDiscovery';

function ApplicationDetail({ applicationId }) {
  return (
    <div>
      <h1>Application Configuration</h1>
      <FieldDiscovery
        applicationId={applicationId}
        onFieldsConfigured={(fields) => {
          console.log('Fields configured:', fields);
        }}
      />
    </div>
  );
}
```

### Using the Encryption Interceptor

```javascript
import encryptionInterceptor from './services/encryptionInterceptor';
import api from './services/api';

// Enable automatic encryption for an application
await encryptionInterceptor.enable('app123');

// Now all API calls will automatically encrypt/decrypt
const response = await api.post('/users', {
  email: 'user@example.com',  // Will be encrypted automatically
  password: 'secret123'        // Will be encrypted automatically
});

// Response data will be automatically decrypted
console.log(response.data);

// Check encryption stats
console.log(encryptionInterceptor.getStats());

// Disable when done
encryptionInterceptor.disable();
```

## Encryption Methods Supported

### Symmetric Encryption
- **AES-256-GCM** - Fast, authenticated encryption (recommended)
- **AES-256-CBC** - Traditional block cipher
- **ChaCha20-Poly1305** - Modern stream cipher

### Asymmetric Encryption
- **RSA-2048** - Standard public key encryption
- **RSA-4096** - High-security public key encryption
- **ECDSA-P256** - Elliptic curve (for signing)
- **ECDSA-P384** - Higher security elliptic curve

### Post-Quantum (UI Ready)
- **Kyber-768** - Post-quantum key encapsulation
- **Dilithium-3** - Post-quantum signatures

## Encryption Types

1. **client_side** - Encryption happens in the browser
2. **server_side** - Encryption happens on the server
3. **end_to_end** - Data encrypted throughout the entire flow
4. **none** - No encryption (default)

## Database Schema (Production)

For production, uncomment the SQLAlchemy models in `models.py` and add to your Flask app:

```python
from models import db, FieldConfiguration, DiscoveredField

app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://...'
db.init_app(app)

with app.app_context():
    db.create_all()
```

Tables created:
- `field_configurations` - Stores encryption configurations
- `discovered_fields` - Stores discovered field information

## Security Considerations

1. **Key Management** - Current implementation uses in-memory keys (POC)
   - **Production:** Use AWS KMS, HashiCorp Vault, or Azure Key Vault

2. **Connection Strings** - Never hardcode database credentials
   - Use environment variables or secret management

3. **PII Detection** - Automatic detection of sensitive fields
   - Customize patterns in `discovery.py`

4. **Encryption at Rest** - Configure database-level encryption

5. **TLS/SSL** - Always use HTTPS for API communication

## Example: Complete Workflow

```javascript
// 1. Discover fields from a sample payload
const discovery = await api.discoverFields('app123', 'runtime_payload', {
  endpoint: '/api/users',
  method: 'POST',
  payload: {
    email: 'user@example.com',
    password: 'secret',
    profile: {
      ssn: '123-45-6789'
    }
  },
  direction: 'request'
});

console.log(`Discovered ${discovery.discovered_count} fields`);

// 2. Configure encryption for sensitive fields
await api.bulkConfigureFields('app123', [
  {
    field_name: 'password',
    encryption_type: 'server_side',
    encryption_method: 'aes_256_gcm',
    is_sensitive: true
  },
  {
    field_name: 'ssn',
    encryption_type: 'end_to_end',
    encryption_method: 'chacha20_poly1305',
    is_pii: true
  }
]);

// 3. Enable automatic encryption
await encryptionInterceptor.enable('app123');

// 4. Make API calls - encryption happens automatically!
const response = await api.post('/users', {
  email: 'user@example.com',
  password: 'secret',      // Encrypted automatically
  profile: {
    ssn: '123-45-6789'    // Encrypted automatically
  }
});

// 5. Response is automatically decrypted
console.log(response.data);
```

## Troubleshooting

### Fields not being encrypted

1. Check field configuration exists:
   ```bash
   curl http://localhost:5001/api/fields/config/application/app123
   ```

2. Verify encryption interceptor is enabled:
   ```javascript
   console.log(encryptionInterceptor.getStats());
   ```

3. Check encryption metadata in response:
   ```javascript
   console.log(response.data._encryption_metadata);
   ```

### Discovery not finding fields

1. Verify payload format (must be valid JSON)
2. Check database connection string
3. Review discovery source configuration
4. Check backend logs for errors

### Performance Issues

1. Use batch/bulk operations when configuring many fields
2. Cache field configurations on frontend
3. Consider server-side encryption for better performance
4. Use AES-GCM (fastest) for high-throughput scenarios

## API Reference

### Discovery Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/fields/discover` | POST | Discover fields from source |
| `/api/fields/discovered` | GET | List discovered fields |
| `/api/fields/discover/auto/:app_id` | POST | Auto-discover from multiple sources |

### Configuration Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/fields/config` | POST | Configure field encryption |
| `/api/fields/config/:field_id` | GET | Get field configuration |
| `/api/fields/config/:field_id` | PUT | Update field configuration |
| `/api/fields/config/:field_id` | DELETE | Delete field configuration |
| `/api/fields/config/application/:app_id` | GET | Get all fields for app |
| `/api/fields/bulk-configure` | POST | Configure multiple fields |

### Encryption Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/fields/encrypt` | POST | Encrypt payload |
| `/api/fields/decrypt` | POST | Decrypt payload |
| `/api/fields/methods` | GET | Get available encryption methods |

## Next Steps

1. **Integrate with your application** - Add FieldDiscovery component to dashboard
2. **Configure production database** - Uncomment SQLAlchemy models
3. **Setup key management** - Integrate with AWS KMS or Vault
4. **Add monitoring** - Track encryption operations
5. **Implement audit logging** - Log all configuration changes
6. **Add field validation** - Validate encrypted data before storage

## Support

For issues or questions:
- Check backend logs: `backend/app/`
- Review browser console for frontend errors
- Test API endpoints with curl/Postman
- Verify field configurations in database

---

**Note:** This is a POC implementation. For production use:
- Enable database persistence (PostgreSQL)
- Integrate proper key management (KMS/Vault)
- Add comprehensive error handling
- Implement audit logging
- Add field validation and sanitization
- Setup monitoring and alerting
