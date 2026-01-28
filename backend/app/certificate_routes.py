"""
Certificate Management Routes - API endpoints for certificate operations
"""

from flask import Blueprint, request, jsonify
from .nginx_manager import nginx_manager
from .application_manager import application_manager
from datetime import datetime
import paramiko

certificate_bp = Blueprint('certificate', __name__)


@certificate_bp.route('/api/certificates/generate', methods=['POST'])
def generate_certificate():
    """
    Generate a new SSL/TLS certificate based on configuration
    Mock implementation - simulates calling a real CA
    """
    try:
        data = request.json
        app_id = data.get('applicationId')
        cert_config = data.get('certificateConfig', {})
        domain = data.get('domain', 'example.com')

        print(f"\n{'='*60}")
        print(f"Certificate Generation Request")
        print(f"{'='*60}")

        # Get application to extract domain
        app = application_manager.get_application(app_id)
        if not app:
            return jsonify({'error': 'Application not found'}), 404

        # Extract domain from app URL
        if app.get('url'):
            from urllib.parse import urlparse
            parsed = urlparse(app['url'])
            domain = parsed.netloc or domain

        # Generate certificate
        cert_data = nginx_manager.generate_certificate(cert_config, domain)

        print(f"{'='*60}\n")

        return jsonify({
            'success': True,
            'message': 'Certificate generated successfully',
            'certificate': {
                'filename': cert_data['certificate_filename'],
                'keyFilename': cert_data['key_filename'],
                'domain': domain,
                'validationLevel': cert_config.get('validationLevel', 'DV'),
                'coverage': cert_config.get('coverage', 'single'),
                'keyAlgorithm': cert_config.get('keyAlgorithm', 'RSA'),
                'tlsVersion': cert_config.get('tlsVersion', 'TLS 1.3'),
                'cipherPreference': cert_config.get('cipherPreference', 'AES-GCM')
            },
            'paths': {
                'certificate': cert_data['certificate_path'],
                'privateKey': cert_data['key_path']
            }
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@certificate_bp.route('/api/certificates/deploy', methods=['POST'])
def deploy_certificate():
    """
    Deploy certificate to remote server and update nginx configuration
    """
    try:
        data = request.json
        app_id = data.get('applicationId')
        cert_config = data.get('certificateConfig', {})
        domain = data.get('domain', 'example.com')

        print(f"\n{'='*60}")
        print(f"Certificate Deployment Request")
        print(f"{'='*60}")

        # Get application
        app = application_manager.get_application(app_id)
        if not app:
            return jsonify({'error': 'Application not found'}), 404

        # Extract domain from app URL
        if app.get('url'):
            from urllib.parse import urlparse
            parsed = urlparse(app['url'])
            domain = parsed.netloc or domain

        # For demo application, simulate the deployment
        if app_id == 'demo-app-001':
            print(f"   🔧 Demo Mode: Simulating deployment")
            print(f"   ✓ Certificate would be generated for {domain}")
            print(f"   ✓ Would deploy to demo server")
            print(f"   ✓ Would update nginx configuration")

            # Update demo app certificate config
            app['certificateConfig'] = {
                'domain': domain,
                'validationLevel': cert_config.get('validationLevel', 'DV'),
                'coverage': cert_config.get('coverage', 'single'),
                'keyAlgorithm': cert_config.get('keyAlgorithm', 'RSA'),
                'tlsVersion': cert_config.get('tlsVersion', 'TLS 1.3'),
                'cipherPreference': cert_config.get('cipherPreference', 'AES-GCM'),
                'certificatePath': '/etc/ssl/certs/demo-shop.crt',
                'keyPath': '/etc/ssl/private/demo-shop.key',
                'deployedAt': datetime.utcnow().isoformat(),
                'status': 'active'
            }
            app['lastUpdated'] = datetime.utcnow().isoformat()
            app['lastCertificateUpdate'] = datetime.utcnow().isoformat()

            # Update layer status based on TLS version
            if cert_config.get('tlsVersion') == 'TLS 1.3':
                app['layers']['browser'] = 'secure'
            elif cert_config.get('tlsVersion') == 'TLS 1.2':
                app['layers']['browser'] = 'standard'

            # Save state
            application_manager._save_applications()
            print(f"   ✓ Certificate configuration saved to application state")
            print(f"{'='*60}\n")

            return jsonify({
                'success': True,
                'message': 'Certificate deployment simulated (demo mode)',
                'details': {
                    'domain': domain,
                    'validationLevel': cert_config.get('validationLevel', 'DV'),
                    'coverage': cert_config.get('coverage', 'single'),
                    'keyAlgorithm': cert_config.get('keyAlgorithm', 'RSA'),
                    'tlsVersion': cert_config.get('tlsVersion', 'TLS 1.3'),
                    'cipherPreference': cert_config.get('cipherPreference', 'AES-GCM'),
                    'status': 'deployed',
                    'deployedAt': app['certificateConfig']['deployedAt']
                }
            })

        # For real applications, perform actual deployment
        ssh = None
        try:
            # Get SSH credentials
            ssh_creds = application_manager.ssh_credentials.get(app_id)
            if not ssh_creds:
                return jsonify({'error': 'No SSH credentials found'}), 404

            # Connect via SSH
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            if ssh_creds['authMethod'] == 'password':
                ssh.connect(
                    hostname=ssh_creds['host'],
                    port=ssh_creds['port'],
                    username=ssh_creds['username'],
                    password=ssh_creds['password']
                )
            else:
                from io import StringIO
                private_key = paramiko.RSAKey.from_private_key(StringIO(ssh_creds['privateKey']))
                ssh.connect(
                    hostname=ssh_creds['host'],
                    port=ssh_creds['port'],
                    username=ssh_creds['username'],
                    pkey=private_key
                )

            # Step 1: Generate certificate
            cert_data = nginx_manager.generate_certificate(cert_config, domain)

            # Step 2: Deploy certificate to server
            deployed_paths = nginx_manager.deploy_certificate_to_server(
                ssh,
                cert_data,
                remote_cert_path='/etc/ssl/certs',
                remote_key_path='/etc/ssl/private'
            )

            # Step 3: Scan all Nginx sites to determine which ones to update
            print(f"\n📡 Scanning Nginx sites for automatic configuration update...")
            nginx_sites = nginx_manager.scan_all_nginx_sites(ssh)
            sites_updated = []

            # Update all sites with matching domains or default site
            for site in nginx_sites:
                should_update = False

                # Check if this site serves the domain we're deploying for
                if domain in site.get('server_names', []):
                    should_update = True
                    print(f"   ✓ Site {site['site_name']} matches domain {domain}")

                # Also update the default site if no specific match
                if site['site_name'] == 'default' and not sites_updated:
                    should_update = True
                    print(f"   ✓ Updating default site")

                if should_update:
                    # Update this site's SSL configuration
                    success = nginx_manager.update_site_ssl_config(
                        ssh,
                        site['site_name'],
                        deployed_paths,
                        cert_config
                    )

                    if success:
                        sites_updated.append(site['site_name'])
                        print(f"   ✓ Updated {site['site_name']}")

            print(f"\n   Summary: Updated {len(sites_updated)} Nginx site(s)")

            # Re-scan Nginx sites to get updated information
            updated_nginx_sites = nginx_manager.scan_all_nginx_sites(ssh)

            # Step 4: Update application data with comprehensive certificate info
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
                'status': 'active',
                'sitesUpdated': sites_updated  # Track which sites were updated
            }

            # Store updated Nginx sites information
            if 'webServerConfig' not in app:
                app['webServerConfig'] = {}
            app['webServerConfig']['nginx_sites'] = updated_nginx_sites

            app['lastUpdated'] = datetime.utcnow().isoformat()
            app['lastCertificateUpdate'] = datetime.utcnow().isoformat()

            # Update layer status based on TLS version
            if cert_config.get('tlsVersion') == 'TLS 1.3':
                app['layers']['browser'] = 'secure'
            elif cert_config.get('tlsVersion') == 'TLS 1.2':
                app['layers']['browser'] = 'standard'

            # Check for quantum-proof algorithms
            if cert_config.get('keyAlgorithm') in ['Kyber', 'Dilithium']:
                app['layers']['browser'] = 'quantum-proof'

            # Save application state to disk
            application_manager._save_applications()
            print(f"   ✓ Certificate configuration saved to application state")

            print(f"{'='*60}\n")

            return jsonify({
                'success': True,
                'message': f"Certificate deployed successfully and {len(sites_updated)} Nginx site(s) updated",
                'details': {
                    'domain': domain,
                    'validationLevel': cert_config.get('validationLevel', 'DV'),
                    'coverage': cert_config.get('coverage', 'single'),
                    'keyAlgorithm': cert_config.get('keyAlgorithm', 'RSA'),
                    'tlsVersion': cert_config.get('tlsVersion', 'TLS 1.3'),
                    'cipherPreference': cert_config.get('cipherPreference', 'AES-GCM'),
                    'status': 'deployed',
                    'paths': deployed_paths,
                    'deployedAt': app['certificateConfig']['deployedAt'],
                    'sitesUpdated': sites_updated,
                    'totalSitesScanned': len(nginx_sites)
                }
            })

        finally:
            if ssh:
                ssh.close()

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@certificate_bp.route('/api/nginx/config/<app_id>', methods=['GET'])
def get_nginx_config(app_id):
    """
    Get current nginx configuration for an application
    """
    try:
        print(f"\n{'='*60}")
        print(f"Nginx Config Read Request")
        print(f"{'='*60}")

        # Get application
        app = application_manager.get_application(app_id)
        if not app:
            return jsonify({'error': 'Application not found'}), 404

        # For demo application, return mock config
        if app_id == 'demo-app-001':
            print(f"   🔧 Demo Mode: Returning mock nginx config")
            print(f"{'='*60}\n")

            return jsonify({
                'success': True,
                'config': {
                    'ssl_enabled': True,
                    'validation_level': 'OV',
                    'coverage': 'wildcard',
                    'key_algorithm': 'RSA',
                    'tls_version': 'TLS 1.3',
                    'cipher_preference': 'AES-GCM',
                    'certificate_path': '/etc/ssl/certs/demo-shop.crt',
                    'certificate_key_path': '/etc/ssl/private/demo-shop.key',
                    'ciphers': ['TLS_AES_256_GCM_SHA384', 'TLS_CHACHA20_POLY1305_SHA256'],
                    'ssl_protocols': ['TLSv1.3']
                }
            })

        # For real applications, read actual nginx config
        ssh = None
        try:
            # Get SSH credentials
            ssh_creds = application_manager.ssh_credentials.get(app_id)
            if not ssh_creds:
                return jsonify({'error': 'No SSH credentials found'}), 404

            # Connect via SSH
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            if ssh_creds['authMethod'] == 'password':
                ssh.connect(
                    hostname=ssh_creds['host'],
                    port=ssh_creds['port'],
                    username=ssh_creds['username'],
                    password=ssh_creds['password']
                )
            else:
                from io import StringIO
                private_key = paramiko.RSAKey.from_private_key(StringIO(ssh_creds['privateKey']))
                ssh.connect(
                    hostname=ssh_creds['host'],
                    port=ssh_creds['port'],
                    username=ssh_creds['username'],
                    pkey=private_key
                )

            # Parse nginx configuration
            config = nginx_manager.parse_nginx_config(ssh)

            print(f"   ✓ Nginx config parsed successfully")
            print(f"{'='*60}\n")

            return jsonify({
                'success': True,
                'config': config
            })

        finally:
            if ssh:
                ssh.close()

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@certificate_bp.route('/api/certificates/config/<app_id>', methods=['GET'])
def get_certificate_config(app_id):
    """
    Get current certificate configuration for an application
    """
    try:
        app = application_manager.get_application(app_id)
        if not app:
            return jsonify({'error': 'Application not found'}), 404

        cert_config = app.get('certificateConfig', {})

        return jsonify({
            'success': True,
            'certificateConfig': cert_config,
            'hasConfiguration': bool(cert_config),
            'lastUpdate': app.get('lastCertificateUpdate')
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@certificate_bp.route('/api/nginx/config/<app_id>/sync', methods=['POST'])
def sync_from_nginx(app_id):
    """
    Sync dashboard state from nginx configuration
    """
    try:
        # Get nginx config
        config_response = get_nginx_config(app_id)
        config_data = config_response.get_json()

        if not config_data.get('success'):
            return config_data, 500

        nginx_config = config_data['config']

        # Update application layer status based on nginx config
        app = application_manager.get_application(app_id)
        if app:
            if nginx_config.get('tls_version') == 'TLS 1.3':
                app['layers']['browser'] = 'secure'
            elif nginx_config.get('tls_version') == 'TLS 1.2':
                app['layers']['browser'] = 'standard'
            elif nginx_config.get('ssl_enabled'):
                app['layers']['browser'] = 'standard'
            else:
                app['layers']['browser'] = 'inactive'

            # Update certificate config from nginx
            app['certificateConfig'] = {
                'domain': nginx_config.get('certificate_info', {}).get('domains', [''])[0],
                'validationLevel': nginx_config.get('validation_level', 'DV'),
                'coverage': nginx_config.get('coverage', 'single'),
                'keyAlgorithm': nginx_config.get('key_algorithm', 'RSA'),
                'tlsVersion': nginx_config.get('tls_version', 'TLS 1.2'),
                'cipherPreference': nginx_config.get('cipher_preference', 'AES-GCM'),
                'certificatePath': nginx_config.get('certificate_path'),
                'keyPath': nginx_config.get('certificate_key_path'),
                'syncedAt': datetime.utcnow().isoformat(),
                'status': 'synced'
            }
            app['lastCertificateUpdate'] = datetime.utcnow().isoformat()

            # Save updated state
            application_manager._save_applications()

        return jsonify({
            'success': True,
            'message': 'Synced from nginx configuration',
            'config': nginx_config,
            'certificateConfig': app.get('certificateConfig')
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500
