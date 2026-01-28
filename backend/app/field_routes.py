"""
Flask routes for field discovery and encryption configuration
"""

from flask import Blueprint, request, jsonify
from app.discovery import APIDiscovery, DatabaseDiscovery
from app.models import field_store, EncryptionType, EncryptionMethod, FieldType, FieldSource
from app.encryption_engine import encryption_engine
import json

field_bp = Blueprint('fields', __name__, url_prefix='/api/fields')


@field_bp.route('/discover', methods=['POST'])
def discover_fields():
    """
    Discover fields from various sources

    Request body:
    {
        "application_id": "app123",
        "source": "api_endpoint | database_schema | openapi | flask_app",
        "config": {
            // Source-specific configuration
        }
    }
    """
    try:
        data = request.get_json()
        app_id = data.get('application_id')
        source = data.get('source')
        config = data.get('config', {})

        if not app_id or not source:
            return jsonify({'error': 'application_id and source are required'}), 400

        api_discovery = APIDiscovery()
        db_discovery = DatabaseDiscovery(config.get('connection_string'))

        discovered_fields = []

        if source == 'openapi':
            openapi_spec = config.get('openapi_spec', {})
            if isinstance(openapi_spec, str):
                openapi_spec = json.loads(openapi_spec)
            discovered_fields = api_discovery.discover_from_openapi(app_id, openapi_spec)

        elif source == 'flask_app':
            # This would require passing the Flask app instance
            # For now, return empty or implement file-based discovery
            discovered_fields = []

        elif source == 'runtime_payload':
            endpoint = config.get('endpoint', '')
            method = config.get('method', 'POST')
            payload = config.get('payload', {})
            direction = config.get('direction', 'request')

            discovered_fields = api_discovery.discover_from_runtime_payload(
                app_id, endpoint, method, payload, direction
            )

        elif source == 'database_postgresql':
            schema = config.get('schema', 'public')
            discovered_fields = db_discovery.discover_from_postgresql(app_id, schema)

        elif source == 'database_mongodb':
            database = config.get('database')
            if not database:
                return jsonify({'error': 'database name required for MongoDB discovery'}), 400
            discovered_fields = db_discovery.discover_from_mongodb(app_id, database)

        else:
            return jsonify({'error': f'Unknown source: {source}'}), 400

        # Store discovered fields
        for field in discovered_fields:
            field_store.add_discovered_field(field['id'], field)

        return jsonify({
            'discovered_count': len(discovered_fields),
            'fields': discovered_fields
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/discover/auto/<app_id>', methods=['POST'])
def auto_discover_fields(app_id):
    """
    Auto-discover fields from multiple sources for an application

    Request body:
    {
        "sources": ["openapi", "database_postgresql"],
        "openapi_url": "http://...",
        "db_connection": "postgresql://..."
    }
    """
    try:
        data = request.get_json() or {}
        sources = data.get('sources', ['runtime_payload'])

        all_discovered = []

        # OpenAPI discovery
        if 'openapi' in sources and data.get('openapi_url'):
            import requests as req
            response = req.get(data['openapi_url'])
            if response.status_code == 200:
                api_discovery = APIDiscovery()
                fields = api_discovery.discover_from_openapi(app_id, response.json())
                all_discovered.extend(fields)

        # Database discovery
        if 'database_postgresql' in sources and data.get('db_connection'):
            db_discovery = DatabaseDiscovery(data['db_connection'])
            schema = data.get('db_schema', 'public')
            fields = db_discovery.discover_from_postgresql(app_id, schema)
            all_discovered.extend(fields)

        # Store all discovered fields
        for field in all_discovered:
            field_store.add_discovered_field(field['id'], field)

        return jsonify({
            'application_id': app_id,
            'discovered_count': len(all_discovered),
            'fields': all_discovered
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/discovered', methods=['GET'])
def get_discovered_fields():
    """
    Get all discovered fields

    Query params:
        - application_id: Filter by app
        - source: Filter by source
        - configured: Filter by configuration status (true/false)
    """
    try:
        app_id = request.args.get('application_id')
        source = request.args.get('source')

        fields = field_store.get_discovered_fields(app_id, source)

        # Filter by configuration status
        configured_filter = request.args.get('configured')
        if configured_filter is not None:
            is_configured = configured_filter.lower() == 'true'
            fields = {
                k: v for k, v in fields.items()
                if (k in field_store.field_configs) == is_configured
            }

        return jsonify({
            'count': len(fields),
            'fields': list(fields.values())
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/config', methods=['POST'])
def configure_field():
    """
    Configure encryption for a field

    Request body:
    {
        "application_id": "app123",
        "field_name": "email",
        "field_path": "user.email",
        "field_type": "input | output | bidirectional",
        "encryption_type": "client_side | server_side | end_to_end | none",
        "encryption_method": "aes_256_gcm | chacha20_poly1305 | ...",
        "is_sensitive": true,
        "is_pii": true
    }
    """
    try:
        data = request.get_json()

        app_id = data.get('application_id')
        field_name = data.get('field_name')

        if not app_id or not field_name:
            return jsonify({'error': 'application_id and field_name are required'}), 400

        # Generate field ID
        field_id = APIDiscovery.generate_field_id(
            app_id,
            data.get('field_path', field_name),
            data.get('source', 'manual')
        )

        # Create configuration
        config = {
            'application_id': app_id,
            'field_name': field_name,
            'field_path': data.get('field_path', field_name),
            'field_type': data.get('field_type', FieldType.BIDIRECTIONAL.value),
            'encryption_type': data.get('encryption_type', EncryptionType.NONE.value),
            'encryption_method': data.get('encryption_method', EncryptionMethod.NONE.value),
            'is_sensitive': data.get('is_sensitive', False),
            'is_pii': data.get('is_pii', False),
            'source': data.get('source', FieldSource.MANUAL.value),
            'metadata': data.get('metadata', {})
        }

        # Store configuration
        field_store.add_field_config(field_id, config)

        return jsonify({
            'field_id': field_id,
            'config': field_store.get_field_config(field_id)
        }), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/config/<field_id>', methods=['GET'])
def get_field_config(field_id):
    """Get field configuration by ID"""
    try:
        config = field_store.get_field_config(field_id)

        if not config:
            return jsonify({'error': 'Field configuration not found'}), 404

        return jsonify(config), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/config/<field_id>', methods=['PUT'])
def update_field_config(field_id):
    """
    Update field encryption configuration

    Request body:
    {
        "encryption_type": "client_side",
        "encryption_method": "aes_256_gcm"
    }
    """
    try:
        data = request.get_json()

        encryption_type = data.get('encryption_type')
        encryption_method = data.get('encryption_method')

        if not encryption_type or not encryption_method:
            return jsonify({'error': 'encryption_type and encryption_method are required'}), 400

        updated = field_store.update_field_encryption(
            field_id,
            encryption_type,
            encryption_method,
            data.get('key_info')
        )

        if not updated:
            return jsonify({'error': 'Field configuration not found'}), 404

        return jsonify(updated), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/config/<field_id>', methods=['DELETE'])
def delete_field_config(field_id):
    """Delete field configuration"""
    try:
        field_store.delete_field_config(field_id)
        return jsonify({'message': 'Field configuration deleted'}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/config/application/<app_id>', methods=['GET'])
def get_application_fields(app_id):
    """Get all field configurations for an application"""
    try:
        fields = field_store.get_fields_by_application(app_id)

        return jsonify({
            'application_id': app_id,
            'count': len(fields),
            'fields': list(fields.values())
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/encrypt', methods=['POST'])
def encrypt_payload():
    """
    Encrypt a payload based on field configurations

    Request body:
    {
        "application_id": "app123",
        "payload": {
            "email": "user@example.com",
            "password": "secret123"
        }
    }
    """
    try:
        data = request.get_json()
        app_id = data.get('application_id')
        payload = data.get('payload', {})

        if not app_id:
            return jsonify({'error': 'application_id is required'}), 400

        encrypted_payload = encryption_engine.process_payload(app_id, payload, operation='encrypt')

        return jsonify({
            'application_id': app_id,
            'encrypted_payload': encrypted_payload
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/decrypt', methods=['POST'])
def decrypt_payload():
    """
    Decrypt a payload based on field configurations

    Request body:
    {
        "application_id": "app123",
        "encrypted_payload": {
            "email": "base64_encrypted_value",
            "_encryption_metadata": {...}
        }
    }
    """
    try:
        data = request.get_json()
        app_id = data.get('application_id')
        encrypted_payload = data.get('encrypted_payload', {})

        if not app_id:
            return jsonify({'error': 'application_id is required'}), 400

        decrypted_payload = encryption_engine.process_payload(app_id, encrypted_payload, operation='decrypt')

        return jsonify({
            'application_id': app_id,
            'decrypted_payload': decrypted_payload
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/bulk-configure', methods=['POST'])
def bulk_configure_fields():
    """
    Bulk configure multiple fields at once

    Request body:
    {
        "application_id": "app123",
        "configurations": [
            {
                "field_name": "email",
                "encryption_type": "client_side",
                "encryption_method": "aes_256_gcm"
            },
            ...
        ]
    }
    """
    try:
        data = request.get_json()
        app_id = data.get('application_id')
        configurations = data.get('configurations', [])

        if not app_id:
            return jsonify({'error': 'application_id is required'}), 400

        results = []

        for config_data in configurations:
            field_name = config_data.get('field_name')
            if not field_name:
                continue

            field_id = APIDiscovery.generate_field_id(
                app_id,
                config_data.get('field_path', field_name),
                config_data.get('source', 'manual')
            )

            config = {
                'application_id': app_id,
                'field_name': field_name,
                'field_path': config_data.get('field_path', field_name),
                'field_type': config_data.get('field_type', FieldType.BIDIRECTIONAL.value),
                'encryption_type': config_data.get('encryption_type', EncryptionType.NONE.value),
                'encryption_method': config_data.get('encryption_method', EncryptionMethod.NONE.value),
                'is_sensitive': config_data.get('is_sensitive', False),
                'is_pii': config_data.get('is_pii', False),
                'source': config_data.get('source', FieldSource.MANUAL.value),
                'metadata': config_data.get('metadata', {})
            }

            field_store.add_field_config(field_id, config)
            results.append({'field_id': field_id, 'field_name': field_name, 'status': 'configured'})

        return jsonify({
            'application_id': app_id,
            'configured_count': len(results),
            'results': results
        }), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@field_bp.route('/methods', methods=['GET'])
def get_encryption_methods():
    """Get available encryption types and methods"""
    return jsonify({
        'encryption_types': [e.value for e in EncryptionType],
        'encryption_methods': [e.value for e in EncryptionMethod],
        'field_types': [e.value for e in FieldType],
        'field_sources': [e.value for e in FieldSource]
    }), 200
