"""
Application Management API Routes
"""

from flask import Blueprint, request, jsonify
from app.application_manager import application_manager

application_bp = Blueprint('applications', __name__, url_prefix='/api/applications')


@application_bp.route('', methods=['GET'])
def get_applications():
    """Get all applications"""
    try:
        applications = application_manager.get_all_applications()
        return jsonify(applications), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@application_bp.route('/<app_id>', methods=['GET'])
def get_application(app_id):
    """Get a specific application"""
    try:
        application = application_manager.get_application(app_id)

        if not application:
            return jsonify({'error': 'Application not found'}), 404

        return jsonify(application), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@application_bp.route('/create', methods=['POST'])
def create_application():
    """Create a new server connection - simplified to only require SSH credentials"""
    try:
        data = request.get_json()

        # Validate required fields - SIMPLIFIED
        required_fields = ['sshHost', 'sshUsername']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        # Require either password or private key
        if 'sshPassword' not in data and 'sshPrivateKey' not in data:
            return jsonify({'error': 'Either sshPassword or sshPrivateKey is required'}), 400

        # Create server connection and scan Nginx automatically
        application = application_manager.create_application(data)

        return jsonify(application), 201
    except Exception as e:
        return jsonify({'error': f'Failed to create server connection: {str(e)}'}), 500


@application_bp.route('/<app_id>', methods=['DELETE'])
def delete_application(app_id):
    """Delete an application"""
    try:
        success = application_manager.delete_application(app_id)

        if not success:
            return jsonify({'error': 'Application not found'}), 404

        return jsonify({'success': True, 'message': 'Application deleted'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@application_bp.route('/<app_id>/refresh', methods=['POST'])
def refresh_application(app_id):
    """Refresh application configuration from server"""
    try:
        application = application_manager.refresh_application(app_id)

        if not application:
            return jsonify({'error': 'Application not found'}), 404

        return jsonify(application), 200
    except Exception as e:
        return jsonify({'error': f'Failed to refresh application: {str(e)}'}), 500


@application_bp.route('/<app_id>/fields/input', methods=['GET'])
def get_input_fields(app_id):
    """Get input fields for an application"""
    try:
        application = application_manager.get_application(app_id)

        if not application:
            return jsonify({'error': 'Application not found'}), 404

        return jsonify(application.get('fieldData', {}).get('inputFields', [])), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@application_bp.route('/<app_id>/fields/output', methods=['GET'])
def get_output_fields(app_id):
    """Get output fields for an application"""
    try:
        application = application_manager.get_application(app_id)

        if not application:
            return jsonify({'error': 'Application not found'}), 404

        return jsonify(application.get('fieldData', {}).get('outputFields', [])), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@application_bp.route('/<app_id>/fields/<field_type>/<int:field_id>', methods=['PUT'])
def update_field_encryption(app_id, field_type, field_id):
    """Update encryption settings for a field"""
    try:
        data = request.get_json()

        if field_type not in ['input', 'output']:
            return jsonify({'error': 'Invalid field type. Must be input or output'}), 400

        updated_field = application_manager.update_field_encryption(
            app_id,
            field_id,
            field_type,
            data
        )

        return jsonify({
            'success': True,
            'field': updated_field,
            'message': f'Field encryption updated and synced to server'
        }), 200

    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': f'Failed to update field: {str(e)}'}), 500


@application_bp.route('/<app_id>/layers/<layer_id>', methods=['PUT'])
def update_layer_encryption(app_id, layer_id):
    """Update encryption settings for a layer"""
    try:
        data = request.get_json()

        result = application_manager.update_layer_encryption(
            app_id,
            layer_id,
            data
        )

        return jsonify({
            'success': True,
            'layer': result,
            'message': f'Layer encryption updated and synced to server'
        }), 200

    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': f'Failed to update layer: {str(e)}'}), 500


@application_bp.route('/<app_id>/nginx-sites', methods=['GET'])
def get_nginx_sites(app_id):
    """Get all Nginx site configurations for a server"""
    try:
        application = application_manager.get_application(app_id)

        if not application:
            return jsonify({'error': 'Application not found'}), 404

        # Get Nginx sites from the simplified structure
        nginx_sites = application.get('nginx_sites', [])

        return jsonify({
            'app_id': app_id,
            'server_name': application.get('name'),
            'connection_status': application.get('connectionStatus', 'unknown'),
            'sites': nginx_sites,
            'total_sites': len(nginx_sites),
            'ssl_enabled_sites': len([s for s in nginx_sites if s.get('ssl_enabled')]),
            'server_info': application.get('server_info', {})
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@application_bp.route('/<app_id>/nginx-sites/<site_name>/update-ssl', methods=['POST'])
def update_nginx_site_ssl(app_id, site_name):
    """Update SSL configuration for a specific Nginx site"""
    try:
        data = request.get_json()

        # Validate required fields
        if 'certificate_path' not in data or 'key_path' not in data:
            return jsonify({'error': 'Missing certificate_path or key_path'}), 400

        # Update the site's SSL configuration
        success = application_manager.update_nginx_site_ssl(
            app_id,
            site_name,
            data.get('certificate_path'),
            data.get('key_path'),
            data.get('cert_config')
        )

        if not success:
            return jsonify({'error': 'Failed to update Nginx site SSL configuration'}), 500

        return jsonify({
            'success': True,
            'message': f'SSL configuration updated for site: {site_name}',
            'site_name': site_name
        }), 200

    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': f'Failed to update site SSL: {str(e)}'}), 500


@application_bp.route('/<app_id>/connection-status', methods=['GET'])
def check_connection_status(app_id):
    """Check if server is online or offline"""
    try:
        result = application_manager.check_connection_status(app_id)
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500
