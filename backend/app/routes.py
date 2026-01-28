from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
import os
from app.certificate_analyzer import CertificateAnalyzer
from app.web_server_manager import WebServerManager

api_bp = Blueprint('api', __name__)
cert_analyzer = CertificateAnalyzer()
web_server_manager = WebServerManager()

ALLOWED_EXTENSIONS = {'pem', 'crt', 'cer', 'key'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'SSL Certificate Manager API is running'}), 200

@api_bp.route('/certificates', methods=['GET'])
def list_certificates():
    """List all uploaded certificates"""
    try:
        cert_dir = current_app.config['UPLOAD_FOLDER']
        certificates = []

        for filename in os.listdir(cert_dir):
            if filename.endswith(('.pem', '.crt', '.cer')):
                filepath = os.path.join(cert_dir, filename)
                analysis = cert_analyzer.analyze_certificate(filepath)
                if analysis:
                    certificates.append({
                        'filename': filename,
                        'analysis': analysis
                    })

        return jsonify({'certificates': certificates}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/certificates/upload', methods=['POST'])
def upload_certificate():
    """Upload a new certificate"""
    try:
        if 'certificate' not in request.files:
            return jsonify({'error': 'No certificate file provided'}), 400

        cert_file = request.files['certificate']
        key_file = request.files.get('private_key')

        if cert_file.filename == '':
            return jsonify({'error': 'No certificate file selected'}), 400

        if cert_file and allowed_file(cert_file.filename):
            cert_filename = secure_filename(cert_file.filename)
            cert_path = os.path.join(current_app.config['UPLOAD_FOLDER'], cert_filename)
            cert_file.save(cert_path)

            # Save private key if provided
            if key_file and allowed_file(key_file.filename):
                key_filename = secure_filename(key_file.filename)
                key_path = os.path.join(current_app.config['UPLOAD_FOLDER'], key_filename)
                key_file.save(key_path)

            # Analyze the uploaded certificate
            analysis = cert_analyzer.analyze_certificate(cert_path)

            return jsonify({
                'message': 'Certificate uploaded successfully',
                'filename': cert_filename,
                'analysis': analysis
            }), 201

        return jsonify({'error': 'Invalid file type'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/certificates/<filename>/analyze', methods=['GET'])
def analyze_certificate(filename):
    """Analyze a specific certificate"""
    try:
        cert_path = os.path.join(current_app.config['UPLOAD_FOLDER'], secure_filename(filename))

        if not os.path.exists(cert_path):
            return jsonify({'error': 'Certificate not found'}), 404

        analysis = cert_analyzer.analyze_certificate(cert_path)

        if analysis:
            return jsonify(analysis), 200
        else:
            return jsonify({'error': 'Failed to analyze certificate'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/certificates/switch', methods=['POST'])
def switch_certificate():
    """Switch the active certificate for a web server"""
    try:
        data = request.get_json()
        cert_filename = data.get('certificate')
        key_filename = data.get('private_key')
        server_type = data.get('server_type', 'nginx')  # nginx or apache
        domain = data.get('domain', 'example.com')

        if not cert_filename or not key_filename:
            return jsonify({'error': 'Certificate and private key required'}), 400

        cert_path = os.path.join(current_app.config['UPLOAD_FOLDER'], secure_filename(cert_filename))
        key_path = os.path.join(current_app.config['UPLOAD_FOLDER'], secure_filename(key_filename))

        if not os.path.exists(cert_path) or not os.path.exists(key_path):
            return jsonify({'error': 'Certificate or key file not found'}), 404

        # Generate configuration
        config = web_server_manager.generate_config(
            server_type=server_type,
            cert_path=cert_path,
            key_path=key_path,
            domain=domain
        )

        # In a real implementation, this would apply the config to the server
        # For POC, we'll just return the configuration

        return jsonify({
            'message': 'Certificate switched successfully',
            'server_type': server_type,
            'configuration': config,
            'note': 'POC Mode: Configuration generated but not applied. In production, this would update the web server and reload it.'
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/servers/supported', methods=['GET'])
def get_supported_servers():
    """Get list of supported web servers"""
    return jsonify({
        'servers': ['nginx', 'apache']
    }), 200

@api_bp.route('/applications/<app_id>/nginx-sites', methods=['GET'])
def get_nginx_sites(app_id):
    """Get Nginx site configurations for a specific application"""
    try:
        import json
        data_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'applications.json')

        with open(data_file, 'r') as f:
            applications = json.load(f)

        if app_id not in applications:
            return jsonify({'error': 'Application not found'}), 404

        app_data = applications[app_id]
        nginx_sites = app_data.get('nginx_sites', [])

        # Calculate stats
        total_sites = len(nginx_sites)
        ssl_enabled_sites = sum(1 for site in nginx_sites if site.get('ssl_enabled', False))

        return jsonify({
            'sites': nginx_sites,
            'total_sites': total_sites,
            'ssl_enabled_sites': ssl_enabled_sites
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500
