"""
QuantumGuard Agent - Python/Flask Example

This example shows how to integrate QuantumGuard with a Python/Flask application.
Install: pip install requests cryptography flask-sqlalchemy
"""

import os
import json
import hmac
import hashlib
import requests
from datetime import datetime
from typing import List, Dict, Any, Optional


class QuantumGuardAgent:
    """QuantumGuard Agent for Python applications"""

    def __init__(self, config: Dict[str, Any]):
        self.api_key = config.get('api_key')
        self.application_id = config.get('application_id')
        self.dashboard_url = config.get('dashboard_url', 'http://localhost:5001')
        self.webhook_secret = config.get('webhook_secret')
        self.auto_discover = config.get('auto_discover', True)

        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        })

    def start(self):
        """Start the agent"""
        print('🔮 QuantumGuard Agent starting...')

        try:
            # Test connection
            self.health_check()
            print('✓ Connected to QuantumGuard Dashboard')

            # Auto-discover fields if enabled
            if self.auto_discover:
                self.discover_fields()

            print('✓ QuantumGuard Agent started successfully')
        except Exception as e:
            print(f'✗ Failed to start QuantumGuard Agent: {str(e)}')
            raise

    def health_check(self) -> Dict[str, Any]:
        """Health check"""
        response = self.session.get(f'{self.dashboard_url}/api/integration/health')
        response.raise_for_status()
        return response.json()

    def discover_sqlalchemy_models(self, base_model):
        """Discover fields from SQLAlchemy models"""
        print('🔍 Discovering SQLAlchemy models...')

        fields = []

        # In production, this would introspect SQLAlchemy models
        # For POC, return mock discovered fields
        mock_fields = [
            {
                'type': 'output_field',
                'fieldName': 'user.email',
                'fieldType': 'string',
                'destination': {
                    'type': 'database',
                    'table': 'users',
                    'column': 'email'
                },
                'dataFlow': 'backend_to_database',
                'sensitivity': 'medium',
                'currentEncryption': {
                    'enabled': True,
                    'type': 'AES-256-GCM',
                    'side': 'server'
                },
                'estimatedSize': '255 bytes'
            },
            {
                'type': 'output_field',
                'fieldName': 'user.password_hash',
                'fieldType': 'string',
                'destination': {
                    'type': 'database',
                    'table': 'users',
                    'column': 'password_hash'
                },
                'dataFlow': 'backend_to_database',
                'sensitivity': 'critical',
                'currentEncryption': {
                    'enabled': True,
                    'type': 'Kyber-768',
                    'side': 'server'
                },
                'estimatedSize': '128 bytes'
            },
            {
                'type': 'output_field',
                'fieldName': 'payment.card_number',
                'fieldType': 'string',
                'destination': {
                    'type': 'database',
                    'table': 'payments',
                    'column': 'card_number_encrypted'
                },
                'dataFlow': 'backend_to_database',
                'sensitivity': 'critical',
                'currentEncryption': {
                    'enabled': True,
                    'type': 'AES-256-GCM',
                    'side': 'server'
                },
                'estimatedSize': '32 bytes'
            }
        ]

        fields.extend(mock_fields)
        print(f'✓ Discovered {len(fields)} database fields')

        if fields:
            self.register_fields(fields)

        return fields

    def discover_flask_routes(self, app):
        """Discover input fields from Flask routes"""
        print('🔍 Discovering Flask routes...')

        fields = []

        # In production, analyze Flask routes and request parsers
        # For POC, return mock discovered fields
        mock_fields = [
            {
                'type': 'input_field',
                'fieldName': 'login.email',
                'fieldType': 'email',
                'location': {
                    'page': '/api/auth/login',
                    'method': 'POST',
                    'framework': 'Flask'
                },
                'sensitivity': 'medium',
                'currentEncryption': {
                    'enabled': True,
                    'type': 'TLS 1.3',
                    'side': 'server'
                }
            },
            {
                'type': 'input_field',
                'fieldName': 'login.password',
                'fieldType': 'password',
                'location': {
                    'page': '/api/auth/login',
                    'method': 'POST',
                    'framework': 'Flask'
                },
                'sensitivity': 'critical',
                'currentEncryption': {
                    'enabled': True,
                    'type': 'Kyber-768',
                    'side': 'client'
                }
            },
            {
                'type': 'output_field',
                'fieldName': 'report.pdf',
                'fieldType': 'file',
                'destination': {
                    'type': 'user_download',
                    'endpoint': '/api/reports/download'
                },
                'dataFlow': 'backend_to_client',
                'sensitivity': 'medium',
                'currentEncryption': {
                    'enabled': False,
                    'type': None,
                    'side': None
                },
                'estimatedSize': '2.5 MB'
            }
        ]

        fields.extend(mock_fields)
        print(f'✓ Discovered {len(fields)} API fields')

        if fields:
            self.register_fields(fields)

        return fields

    def register_fields(self, fields: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Register fields with QuantumGuard dashboard"""
        print(f'📤 Registering {len(fields)} fields with QuantumGuard...')

        try:
            response = self.session.post(
                f'{self.dashboard_url}/api/integration/fields/register',
                json={
                    'applicationId': self.application_id,
                    'fields': fields
                }
            )
            response.raise_for_status()

            result = response.json()
            print('✓ Fields registered successfully')
            print(f'  - Input fields: {result["totalInputFields"]}')
            print(f'  - Output fields: {result["totalOutputFields"]}')

            return result
        except Exception as e:
            print(f'✗ Failed to register fields: {str(e)}')
            raise

    def register_field(self, field: Dict[str, Any]) -> Dict[str, Any]:
        """Manually register a single field"""
        return self.register_fields([field])

    def handle_config_update(self, request):
        """
        Handle webhook from QuantumGuard dashboard
        Use this in your Flask route handler

        @app.route('/api/quantumguard/config-update', methods=['POST'])
        def handle_quantumguard_config():
            return agent.handle_config_update(request)
        """
        signature = request.headers.get('X-QuantumGuard-Signature', '')
        payload = request.get_json()

        # Verify signature
        if not self.verify_webhook_signature(payload, signature):
            return {'error': 'Invalid webhook signature'}, 401

        change_id = payload['changeId']
        changes = payload['changes']

        print(f'📥 Received config update: {change_id}')

        results = []

        for change in changes:
            try:
                action = change['action']

                if action == 'update_encryption':
                    self._update_field_encryption(
                        change['fieldName'],
                        change['newConfig']
                    )
                    results.append({
                        'fieldName': change['fieldName'],
                        'status': 'applied',
                        'message': 'Encryption updated successfully'
                    })

                elif action == 'enable_encryption':
                    self._enable_field_encryption(
                        change['fieldName'],
                        change['newConfig']
                    )
                    results.append({
                        'fieldName': change['fieldName'],
                        'status': 'applied',
                        'message': 'Encryption enabled'
                    })

                elif action == 'disable_encryption':
                    self._disable_field_encryption(change['fieldName'])
                    results.append({
                        'fieldName': change['fieldName'],
                        'status': 'applied',
                        'message': 'Encryption disabled'
                    })

                else:
                    results.append({
                        'fieldName': change['fieldName'],
                        'status': 'skipped',
                        'message': f'Unknown action: {action}'
                    })

            except Exception as e:
                results.append({
                    'fieldName': change['fieldName'],
                    'status': 'failed',
                    'message': str(e)
                })

        # Confirm changes with dashboard
        self.confirm_config_update(change_id, results)

        return {
            'status': 'completed',
            'changeId': change_id,
            'appliedAt': datetime.utcnow().isoformat(),
            'results': results
        }, 200

    def verify_webhook_signature(self, payload: Dict[str, Any], signature: str) -> bool:
        """Verify webhook signature"""
        if not self.webhook_secret:
            print('⚠ Webhook secret not configured, skipping signature verification')
            return True

        expected_signature = hmac.new(
            self.webhook_secret.encode(),
            json.dumps(payload).encode(),
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(signature, expected_signature)

    def confirm_config_update(self, change_id: str, results: List[Dict[str, Any]]):
        """Confirm configuration update was applied"""
        try:
            response = self.session.post(
                f'{self.dashboard_url}/api/integration/config/confirm',
                json={
                    'changeId': change_id,
                    'results': results
                }
            )
            response.raise_for_status()
            print('✓ Configuration update confirmed')
        except Exception as e:
            print(f'✗ Failed to confirm config update: {str(e)}')

    def _update_field_encryption(self, field_name: str, new_config: Dict[str, Any]):
        """Internal: Update field encryption"""
        print(f'  🔄 Updating encryption for {field_name}: {new_config}')

        # In production, this would:
        # 1. Update encryption configuration in your application
        # 2. Reload encryption keys if needed
        # 3. Update middleware/interceptors
        # 4. Potentially re-encrypt existing data

        # For POC, simulate the update
        import time
        time.sleep(0.5)

        print(f'  ✓ Encryption updated for {field_name}')

    def _enable_field_encryption(self, field_name: str, config: Dict[str, Any]):
        """Internal: Enable field encryption"""
        print(f'  🔐 Enabling encryption for {field_name}')
        self._update_field_encryption(field_name, config)

    def _disable_field_encryption(self, field_name: str):
        """Internal: Disable field encryption"""
        print(f'  🔓 Disabling encryption for {field_name}')

        # In production, carefully handle disabling encryption
        import time
        time.sleep(0.5)

        print(f'  ✓ Encryption disabled for {field_name}')

    def discover_fields(self):
        """Discover all fields (convenience method)"""
        # This would be called with actual app objects in production
        print('📋 Field discovery requires app context')
        print('   Call discover_sqlalchemy_models(db.Model) and')
        print('   discover_flask_routes(app) in your application')

    def get_public_key(self, encryption_type: str = 'Kyber-768') -> str:
        """Get public key for client-side encryption"""
        response = self.session.post(
            f'{self.dashboard_url}/api/integration/encryption/keys',
            json={'encryptionType': encryption_type}
        )
        response.raise_for_status()
        return response.json()['keys']['publicKey']


# ============================================================================
# USAGE EXAMPLE
# ============================================================================

"""
# In your Flask app:

from flask import Flask, request
from flask_sqlalchemy import SQLAlchemy
from quantumguard_agent import QuantumGuardAgent
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
db = SQLAlchemy(app)

# Initialize agent
agent = QuantumGuardAgent({
    'api_key': os.getenv('QUANTUMGUARD_API_KEY'),
    'application_id': 'myapp-prod',
    'dashboard_url': 'http://localhost:5001',
    'webhook_secret': os.getenv('QUANTUMGUARD_WEBHOOK_SECRET'),
    'auto_discover': False  # We'll manually trigger discovery
})

# Start agent
agent.start()

# Discover fields after app initialization
with app.app_context():
    agent.discover_sqlalchemy_models(db.Model)
    agent.discover_flask_routes(app)

# Webhook endpoint
@app.route('/api/quantumguard/config-update', methods=['POST'])
def handle_quantumguard_config():
    result, status = agent.handle_config_update(request)
    return result, status

# Example: Client-side encryption helper
@app.route('/api/encryption/public-key', methods=['GET'])
def get_encryption_key():
    encryption_type = request.args.get('type', 'Kyber-768')
    public_key = agent.get_public_key(encryption_type)
    return {'publicKey': public_key}

# Example: Manual field registration
@app.route('/api/admin/register-field', methods=['POST'])
def register_custom_field():
    field_data = request.get_json()
    result = agent.register_field(field_data)
    return result

if __name__ == '__main__':
    app.run(debug=True, port=5000)
"""


# ============================================================================
# ENCRYPTION HELPER CLASSES
# ============================================================================

class QuantumGuardCrypto:
    """Helper class for encryption/decryption"""

    def __init__(self, encryption_type: str = 'AES-256-GCM', key: Optional[str] = None):
        self.encryption_type = encryption_type
        self.key = key

    def encrypt(self, data: str) -> str:
        """Encrypt data"""
        # In production, implement actual encryption
        # For POC, simulate encryption
        return f"encrypted_{self.encryption_type}_{data}"

    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt data"""
        # In production, implement actual decryption
        # For POC, simulate decryption
        if encrypted_data.startswith('encrypted_'):
            parts = encrypted_data.split('_', 2)
            return parts[2] if len(parts) > 2 else encrypted_data
        return encrypted_data


# Example SQLAlchemy model with encrypted fields
"""
from sqlalchemy.ext.hybrid import hybrid_property
from quantumguard_agent import QuantumGuardCrypto

crypto = QuantumGuardCrypto(encryption_type='AES-256-GCM', key=os.getenv('ENCRYPTION_KEY'))

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    _password_hash = db.Column('password_hash', db.String(255), nullable=False)

    @hybrid_property
    def password_hash(self):
        # Decrypt when reading
        return crypto.decrypt(self._password_hash)

    @password_hash.setter
    def password_hash(self, value):
        # Encrypt when writing
        self._password_hash = crypto.encrypt(value)
"""
