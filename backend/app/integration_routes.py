"""
QuantumGuard Integration API Routes
Handles field registration, configuration updates, and webhook management
"""

from flask import Blueprint, request, jsonify
from datetime import datetime
import hmac
import hashlib
import json

integration_bp = Blueprint('integration', __name__, url_prefix='/api/integration')

# In-memory storage for POC (replace with database in production)
registered_applications = {}
field_registry = {}
configuration_changes = {}
webhooks = {}

# Mock API key for POC
VALID_API_KEYS = {
    'test-api-key-12345': {
        'applicationId': 'demo-app',
        'name': 'Demo Application',
        'webhookSecret': 'webhook-secret-67890'
    }
}


def verify_api_key():
    """Verify API key from Authorization header"""
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return None

    api_key = auth_header.replace('Bearer ', '')
    return VALID_API_KEYS.get(api_key)


@integration_bp.route('/health', methods=['GET'])
def integration_health():
    """Health check for integration API"""
    return jsonify({
        'status': 'healthy',
        'service': 'QuantumGuard Integration API',
        'timestamp': datetime.utcnow().isoformat()
    })


@integration_bp.route('/applications/register', methods=['POST'])
def register_application():
    """Register a new application with QuantumGuard"""
    data = request.get_json()

    app_config = {
        'applicationId': data.get('applicationId'),
        'name': data.get('name'),
        'environment': data.get('environment', 'production'),
        'webhookUrl': data.get('webhookUrl'),
        'capabilities': data.get('capabilities', []),
        'registeredAt': datetime.utcnow().isoformat()
    }

    app_id = app_config['applicationId']
    registered_applications[app_id] = app_config

    # Generate API key (in production, use secure key generation)
    api_key = f"qg-{app_id}-{hashlib.sha256(app_id.encode()).hexdigest()[:16]}"
    webhook_secret = f"ws-{hashlib.sha256((app_id + 'secret').encode()).hexdigest()[:32]}"

    return jsonify({
        'success': True,
        'apiKey': api_key,
        'webhookSecret': webhook_secret,
        'application': app_config
    }), 201


@integration_bp.route('/fields/register', methods=['POST'])
def register_fields():
    """Register or update fields from an application"""
    app_config = verify_api_key()
    if not app_config:
        return jsonify({'error': 'Invalid API key'}), 401

    data = request.get_json()
    app_id = data.get('applicationId')
    fields = data.get('fields', [])

    if app_id not in field_registry:
        field_registry[app_id] = {
            'inputFields': [],
            'outputFields': [],
            'lastUpdated': None
        }

    # Process and store fields
    for field in fields:
        field['registeredAt'] = datetime.utcnow().isoformat()
        field['applicationId'] = app_id

        # Categorize by type
        if field.get('type') == 'input_field':
            # Update or add input field
            existing = next((f for f in field_registry[app_id]['inputFields']
                           if f['fieldName'] == field['fieldName']), None)
            if existing:
                field_registry[app_id]['inputFields'].remove(existing)
            field_registry[app_id]['inputFields'].append(field)
        else:
            # Update or add output field
            existing = next((f for f in field_registry[app_id]['outputFields']
                           if f['fieldName'] == field['fieldName']), None)
            if existing:
                field_registry[app_id]['outputFields'].remove(existing)
            field_registry[app_id]['outputFields'].append(field)

    field_registry[app_id]['lastUpdated'] = datetime.utcnow().isoformat()

    return jsonify({
        'success': True,
        'applicationId': app_id,
        'fieldsRegistered': len(fields),
        'totalInputFields': len(field_registry[app_id]['inputFields']),
        'totalOutputFields': len(field_registry[app_id]['outputFields']),
        'timestamp': datetime.utcnow().isoformat()
    })


@integration_bp.route('/fields/list', methods=['GET'])
def list_fields():
    """Get all registered fields for an application"""
    app_config = verify_api_key()
    if not app_config:
        return jsonify({'error': 'Invalid API key'}), 401

    app_id = request.args.get('applicationId', app_config['applicationId'])
    field_type = request.args.get('type')  # 'input' or 'output'

    if app_id not in field_registry:
        return jsonify({
            'applicationId': app_id,
            'inputFields': [],
            'outputFields': []
        })

    registry = field_registry[app_id]

    if field_type == 'input':
        return jsonify({
            'applicationId': app_id,
            'fields': registry['inputFields'],
            'count': len(registry['inputFields'])
        })
    elif field_type == 'output':
        return jsonify({
            'applicationId': app_id,
            'fields': registry['outputFields'],
            'count': len(registry['outputFields'])
        })
    else:
        return jsonify({
            'applicationId': app_id,
            'inputFields': registry['inputFields'],
            'outputFields': registry['outputFields'],
            'totalFields': len(registry['inputFields']) + len(registry['outputFields']),
            'lastUpdated': registry['lastUpdated']
        })


@integration_bp.route('/fields/statistics', methods=['POST'])
def report_statistics():
    """Receive field usage statistics from application"""
    app_config = verify_api_key()
    if not app_config:
        return jsonify({'error': 'Invalid API key'}), 401

    data = request.get_json()
    app_id = data.get('applicationId')

    # Store statistics (in production, use time-series database)
    stats_key = f"{app_id}:{datetime.utcnow().isoformat()}"

    return jsonify({
        'success': True,
        'received': True,
        'timestamp': datetime.utcnow().isoformat()
    })


@integration_bp.route('/config/update', methods=['POST'])
def update_configuration():
    """Update encryption configuration for specific fields (called from dashboard)"""
    data = request.get_json()

    app_id = data.get('applicationId')
    changes = data.get('changes', [])

    if app_id not in field_registry:
        return jsonify({'error': 'Application not found'}), 404

    # Create change request
    change_id = f"change-{hashlib.sha256(json.dumps(changes).encode()).hexdigest()[:12]}"

    configuration_changes[change_id] = {
        'changeId': change_id,
        'applicationId': app_id,
        'changes': changes,
        'status': 'pending',
        'createdAt': datetime.utcnow().isoformat(),
        'appliedAt': None
    }

    # Send webhook to application
    app_config = registered_applications.get(app_id)
    if app_config and app_config.get('webhookUrl'):
        webhook_payload = {
            'changeId': change_id,
            'timestamp': datetime.utcnow().isoformat(),
            'changes': changes
        }

        # In production, send actual webhook request
        # For POC, we'll simulate this
        webhooks[change_id] = {
            'url': app_config['webhookUrl'],
            'payload': webhook_payload,
            'status': 'sent',
            'sentAt': datetime.utcnow().isoformat()
        }

        return jsonify({
            'success': True,
            'changeId': change_id,
            'status': 'webhook_sent',
            'webhookUrl': app_config['webhookUrl'],
            'message': 'Configuration change request sent to application'
        })
    else:
        return jsonify({
            'success': True,
            'changeId': change_id,
            'status': 'pending',
            'message': 'Configuration change created. Application needs to poll for changes.'
        })


@integration_bp.route('/config/confirm', methods=['POST'])
def confirm_configuration_change():
    """Application confirms that configuration change was applied"""
    data = request.get_json()

    change_id = data.get('changeId')
    results = data.get('results', [])

    if change_id not in configuration_changes:
        return jsonify({'error': 'Change ID not found'}), 404

    configuration_changes[change_id]['status'] = 'applied'
    configuration_changes[change_id]['appliedAt'] = datetime.utcnow().isoformat()
    configuration_changes[change_id]['results'] = results

    # Update field registry with new encryption settings
    app_id = configuration_changes[change_id]['applicationId']
    for result in results:
        if result['status'] == 'applied':
            field_name = result['fieldName']

            # Find and update the field in registry
            for field in field_registry[app_id]['inputFields']:
                if field['fieldName'] == field_name:
                    # Find the corresponding change
                    change = next((c for c in configuration_changes[change_id]['changes']
                                 if c['fieldName'] == field_name), None)
                    if change:
                        field['currentEncryption'] = change['newConfig']

            for field in field_registry[app_id]['outputFields']:
                if field['fieldName'] == field_name:
                    change = next((c for c in configuration_changes[change_id]['changes']
                                 if c['fieldName'] == field_name), None)
                    if change:
                        field['currentEncryption'] = change['newConfig']

    return jsonify({
        'success': True,
        'changeId': change_id,
        'status': 'confirmed',
        'message': 'Configuration changes confirmed and applied'
    })


@integration_bp.route('/config/changes', methods=['GET'])
def get_configuration_changes():
    """Get pending configuration changes for an application"""
    app_config = verify_api_key()
    if not app_config:
        return jsonify({'error': 'Invalid API key'}), 401

    app_id = request.args.get('applicationId', app_config['applicationId'])
    status = request.args.get('status', 'pending')

    # Filter changes by application and status
    filtered_changes = [
        change for change in configuration_changes.values()
        if change['applicationId'] == app_id and change['status'] == status
    ]

    return jsonify({
        'applicationId': app_id,
        'changes': filtered_changes,
        'count': len(filtered_changes)
    })


@integration_bp.route('/webhooks/verify', methods=['POST'])
def verify_webhook_signature():
    """Verify webhook signature (helper endpoint for testing)"""
    data = request.get_json()

    payload = data.get('payload')
    signature = data.get('signature')
    secret = data.get('secret')

    # Calculate expected signature
    expected_signature = hmac.new(
        secret.encode(),
        json.dumps(payload).encode(),
        hashlib.sha256
    ).hexdigest()

    is_valid = hmac.compare_digest(signature, expected_signature)

    return jsonify({
        'valid': is_valid,
        'expectedSignature': expected_signature if not is_valid else None
    })


@integration_bp.route('/encryption/keys', methods=['POST'])
def generate_encryption_keys():
    """Generate encryption keys for an application"""
    app_config = verify_api_key()
    if not app_config:
        return jsonify({'error': 'Invalid API key'}), 401

    data = request.get_json()
    encryption_type = data.get('encryptionType', 'AES-256-GCM')

    # In production, generate real keys using proper crypto libraries
    # For POC, return mock keys
    mock_keys = {
        'Kyber-768': {
            'publicKey': 'kyber-public-key-base64-encoded...',
            'privateKey': 'kyber-private-key-base64-encoded...',
            'algorithm': 'Kyber-768'
        },
        'AES-256-GCM': {
            'key': 'aes-256-key-base64-encoded...',
            'algorithm': 'AES-256-GCM'
        },
        'TLS 1.3': {
            'certificate': '/path/to/tls13-cert.pem',
            'privateKey': '/path/to/tls13-key.pem',
            'algorithm': 'TLS 1.3'
        },
        'TLS 1.2': {
            'certificate': '/path/to/tls12-cert.pem',
            'privateKey': '/path/to/tls12-key.pem',
            'algorithm': 'TLS 1.2'
        }
    }

    return jsonify({
        'success': True,
        'encryptionType': encryption_type,
        'keys': mock_keys.get(encryption_type, {}),
        'expiresAt': '2026-11-13T00:00:00Z',
        'rotationPolicy': '90d'
    })


@integration_bp.route('/discovery/scan', methods=['POST'])
def trigger_discovery_scan():
    """Trigger a field discovery scan (agent calls this when ready)"""
    app_config = verify_api_key()
    if not app_config:
        return jsonify({'error': 'Invalid API key'}), 401

    data = request.get_json()
    app_id = data.get('applicationId')
    scan_type = data.get('scanType', 'full')  # 'full', 'incremental'

    # In production, this would queue a discovery job
    scan_data = f"{app_id}{datetime.utcnow().isoformat()}"
    scan_id = f"scan-{hashlib.sha256(scan_data.encode()).hexdigest()[:12]}"

    return jsonify({
        'success': True,
        'scanId': scan_id,
        'status': 'queued',
        'message': f'Discovery scan {scan_type} queued for application {app_id}'
    })
