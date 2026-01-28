"""
Application Manager - Handles SSH connections and configuration discovery
"""

import paramiko
import yaml
import json
import re
import os
from datetime import datetime
from typing import Dict, Any, Optional, List
import hashlib

# Import advanced discovery engine
from app.advanced_discovery import run_advanced_discovery
from app.nginx_manager import nginx_manager


class ApplicationManager:
    """Manages applications with SSH-based configuration discovery"""

    def __init__(self):
        # Storage files
        self.storage_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
        os.makedirs(self.storage_dir, exist_ok=True)

        self.applications_file = os.path.join(self.storage_dir, 'applications.json')
        self.credentials_file = os.path.join(self.storage_dir, 'credentials.json')

        # In-memory storage for POC (replace with database in production)
        self.applications = {}

        # Store SSH credentials (encrypted in production)
        self.ssh_credentials = {}

        # Load existing applications from file
        self._load_applications()

        # Create demo application if none exist
        if not self.applications:
            self._create_demo_application()

    def create_application(self, app_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new server connection - simplified to only require SSH credentials
        Automatically scans Nginx configuration and discovers running applications
        """

        # Generate unique ID
        app_id = hashlib.sha256(f"{app_data['sshHost']}{datetime.utcnow().isoformat()}".encode()).hexdigest()[:12]

        # Simplified application structure - only SSH and discovered data
        application = {
            'id': app_id,
            'name': app_data.get('name', f"Server {app_data['sshHost']}"),
            'url': app_data.get('url', f"http://{app_data['sshHost']}"),  # Default URL from SSH host
            'description': app_data.get('description', ''),
            'icon': app_data.get('icon', '🖥️'),
            'ssh': {
                'host': app_data['sshHost'],
                'port': int(app_data.get('sshPort', 22)),
                'username': app_data['sshUsername'],
                'authMethod': app_data.get('sshAuthMethod', 'password'),
            },
            'connectionStatus': 'checking',  # checking, online, offline
            'lastConnectionCheck': datetime.utcnow().isoformat(),
            'status': 'scanning',
            'createdAt': datetime.utcnow().isoformat(),
            'lastUpdated': None,
            'nginx_sites': [],  # Will be populated by discovery
            'server_info': {}   # Will store server details
        }

        # Store application
        self.applications[app_id] = application

        # Store SSH credentials securely (in production, encrypt these)
        self.ssh_credentials[app_id] = {
            'host': app_data['sshHost'],
            'port': int(app_data.get('sshPort', 22)),
            'username': app_data['sshUsername'],
            'authMethod': app_data.get('sshAuthMethod', 'password'),
            'password': app_data.get('sshPassword'),
            'privateKey': app_data.get('sshPrivateKey')
        }

        try:
            # Connect via SSH and scan Nginx configuration
            self._scan_nginx_configuration(app_id)
            application['status'] = 'active'
            application['connectionStatus'] = 'online'
        except Exception as e:
            application['status'] = 'error'
            application['errorMessage'] = str(e)
            application['connectionStatus'] = 'offline'
            print(f"Error scanning Nginx configuration: {str(e)}")

        application['lastUpdated'] = datetime.utcnow().isoformat()

        # Save application to storage
        self._save_applications()

        return application

    def _scan_nginx_configuration(self, app_id: str):
        """
        Connect to server via SSH and scan Nginx configuration only
        Simplified method - focuses only on Nginx discovery
        """
        app = self.applications[app_id]
        ssh = None

        try:
            # Create SSH connection
            ssh = self._get_ssh_connection(app_id)

            print(f"\n{'='*60}")
            print(f"Scanning Nginx Configuration for {app['ssh']['host']}")
            print(f"{'='*60}")

            # 1. Get server info
            print("Gathering server information...")
            server_info = self._get_server_info(ssh)
            app['server_info'] = server_info
            print(f"   ✓ Server: {server_info.get('hostname', 'Unknown')}")
            print(f"   ✓ OS: {server_info.get('os', 'Unknown')}")

            # 2. Scan all Nginx sites
            print("\nScanning Nginx sites...")
            nginx_sites = nginx_manager.scan_all_nginx_sites(ssh)
            app['nginx_sites'] = nginx_sites

            print(f"   ✓ Found {len(nginx_sites)} Nginx site(s)")

            # Log discovered sites
            for site in nginx_sites:
                print(f"\n   Site: {site['site_name']}")
                print(f"     - Ports: {', '.join(map(str, site['ports']))}")
                print(f"     - SSL Enabled: {site['ssl_enabled']}")
                if site['ssl_enabled']:
                    print(f"     - TLS Version: {site.get('tls_version', 'N/A')}")

                # Show running application if detected
                if site.get('running_application'):
                    app_info = site['running_application']
                    print(f"     - Running: {app_info['process_name']} (PID: {app_info['pid']}, Port: {app_info['port']})")

            print(f"\n{'='*60}\n")

        except Exception as e:
            print(f"Error scanning Nginx configuration: {str(e)}")
            raise
        finally:
            if ssh:
                ssh.close()

    def _get_server_info(self, ssh: paramiko.SSHClient) -> Dict[str, Any]:
        """Get basic server information"""
        info = {}

        try:
            # Get hostname
            stdin, stdout, stderr = ssh.exec_command('hostname')
            info['hostname'] = stdout.read().decode().strip()

            # Get OS info
            stdin, stdout, stderr = ssh.exec_command('uname -a')
            info['os'] = stdout.read().decode().strip()

            # Get uptime
            stdin, stdout, stderr = ssh.exec_command('uptime -p 2>/dev/null || uptime')
            info['uptime'] = stdout.read().decode().strip()

            # Check if Nginx is installed
            stdin, stdout, stderr = ssh.exec_command('which nginx')
            nginx_path = stdout.read().decode().strip()
            info['nginx_installed'] = bool(nginx_path)
            info['nginx_path'] = nginx_path

            if nginx_path:
                # Get Nginx version
                stdin, stdout, stderr = ssh.exec_command('nginx -v 2>&1')
                info['nginx_version'] = stdout.read().decode().strip()

        except Exception as e:
            print(f"Error getting server info: {str(e)}")

        return info

    # COMMENTED OUT - Old discovery method with field tracking
    # def _discover_configuration(self, app_id: str, app_data: Dict[str, Any]):
    #     """Connect to server via SSH and discover configuration"""
    #     pass

    def _parse_web_server_config(self, ssh: paramiko.SSHClient, web_server: str) -> Dict[str, Any]:
        """
        Parse web server configuration
        Now scans ALL Nginx sites in sites-enabled and detects running applications
        """

        config = {
            'ssl_enabled': False,
            'tls_version': None,
            'certificate_path': None,
            'ciphers': [],
            'nginx_sites': []  # New: Store all discovered Nginx sites
        }

        try:
            if web_server == 'nginx':
                # Use the new comprehensive Nginx scanner
                print("Scanning all Nginx sites in /etc/nginx/sites-enabled...")
                nginx_sites = nginx_manager.scan_all_nginx_sites(ssh)
                config['nginx_sites'] = nginx_sites

                # Determine overall SSL status from all sites
                if nginx_sites:
                    # Check if any site has SSL enabled
                    ssl_sites = [site for site in nginx_sites if site.get('ssl_enabled')]
                    if ssl_sites:
                        config['ssl_enabled'] = True

                        # Use the most secure TLS version found
                        tls_versions = []
                        for site in ssl_sites:
                            if site.get('tls_version'):
                                tls_versions.append(site['tls_version'])

                        if 'TLS 1.3' in tls_versions:
                            config['tls_version'] = 'TLS 1.3'
                        elif 'TLS 1.2' in tls_versions:
                            config['tls_version'] = 'TLS 1.2'
                        elif 'TLS 1.1' in tls_versions:
                            config['tls_version'] = 'TLS 1.1'
                        elif tls_versions:
                            config['tls_version'] = tls_versions[0]

                        # Use the first site's certificate path as default
                        if ssl_sites[0].get('certificate_path'):
                            config['certificate_path'] = ssl_sites[0]['certificate_path']

                        # Aggregate ciphers from all sites
                        all_ciphers = set()
                        for site in ssl_sites:
                            all_ciphers.update(site.get('ciphers', []))
                        config['ciphers'] = list(all_ciphers)

                    print(f"Found {len(nginx_sites)} Nginx site(s), {len(ssl_sites)} with SSL enabled")

                    # Log application detection results
                    for site in nginx_sites:
                        if site.get('running_application'):
                            app = site['running_application']
                            print(f"  - {site['site_name']}: {app['process_name']} on port {app['port']} (PID: {app['pid']})")

            elif web_server == 'apache':
                # Check Apache SSL config (legacy method)
                stdin, stdout, stderr = ssh.exec_command('cat /etc/apache2/sites-enabled/*ssl*.conf')
                apache_config = stdout.read().decode()

                if 'SSLEngine on' in apache_config:
                    config['ssl_enabled'] = True

                    # Extract TLS version
                    tls_match = re.search(r'SSLProtocol\s+([^\n]+)', apache_config)
                    if tls_match:
                        protocols = tls_match.group(1)
                        if 'TLSv1.3' in protocols:
                            config['tls_version'] = 'TLSv1.3'
                        elif 'TLSv1.2' in protocols:
                            config['tls_version'] = 'TLSv1.2'

        except Exception as e:
            print(f"Web server config parsing error: {str(e)}")

        return config

    def _parse_quantumguard_config(self, ssh: paramiko.SSHClient, config_path: str) -> Optional[Dict[str, Any]]:
        """Find and parse QuantumGuard YAML configuration file"""

        try:
            # Try to read the config file
            stdin, stdout, stderr = ssh.exec_command(f'cat {config_path}')
            error = stderr.read().decode()

            if error and 'No such file' in error:
                print(f"Config file not found at {config_path}")
                return None

            config_content = stdout.read().decode()

            if not config_content:
                return None

            # Parse YAML
            config = yaml.safe_load(config_content)
            return config

        except Exception as e:
            print(f"Config file parsing error: {str(e)}")
            return None

    def _process_quantumguard_config(self, app_id: str, config: Dict[str, Any]):
        """Process QuantumGuard configuration and populate field data"""

        app = self.applications[app_id]

        # Process input fields
        if 'inputFields' in config:
            for field in config['inputFields']:
                processed_field = {
                    'id': len(app['fieldData']['inputFields']) + 1,
                    'fieldName': field.get('name'),
                    'fieldType': field.get('type', 'text'),
                    'page': field.get('page', '/'),
                    'encrypted': field.get('encrypted', False),
                    'encryptionType': field.get('encryptionType', 'TLS 1.3'),
                    'encryptionSide': field.get('encryptionSide', 'client'),
                    'timestamp': datetime.utcnow().isoformat()
                }
                app['fieldData']['inputFields'].append(processed_field)

        # Process output fields
        if 'outputFields' in config:
            for field in config['outputFields']:
                processed_field = {
                    'id': len(app['fieldData']['outputFields']) + 1,
                    'fieldName': field.get('name'),
                    'fieldType': field.get('type', 'object'),
                    'destination': field.get('destination', 'Database'),
                    'encrypted': field.get('encrypted', False),
                    'encryptionType': field.get('encryptionType', 'AES-256-GCM'),
                    'encryptionSide': field.get('encryptionSide', 'server'),
                    'dataSize': field.get('dataSize', 'Unknown')
                }
                app['fieldData']['outputFields'].append(processed_field)

        # Process encryption layers
        if 'layers' in config:
            for layer_name, layer_config in config['layers'].items():
                if layer_name in app['layers']:
                    encryption_type = layer_config.get('encryptionType', '').lower()
                    if 'kyber' in encryption_type:
                        app['layers'][layer_name] = 'quantum-proof'
                    elif encryption_type:
                        app['layers'][layer_name] = 'secure'

    def _calculate_statistics(self, app_id: str):
        """Calculate field statistics for an application"""

        app = self.applications[app_id]

        input_fields = app['fieldData']['inputFields']
        output_fields = app['fieldData']['outputFields']

        app['inputFields'] = len(input_fields)
        app['outputFields'] = len(output_fields)

        encrypted_count = sum(1 for f in input_fields + output_fields if f.get('encrypted', False))
        app['encryptedFields'] = encrypted_count

        quantum_count = sum(1 for f in input_fields + output_fields
                          if f.get('encrypted', False) and 'kyber' in f.get('encryptionType', '').lower())
        app['quantumProof'] = quantum_count

    def get_all_applications(self) -> List[Dict[str, Any]]:
        """Get all applications"""
        return list(self.applications.values())

    def get_application(self, app_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific application"""
        return self.applications.get(app_id)

    def delete_application(self, app_id: str) -> bool:
        """Delete an application"""
        if app_id in self.applications:
            del self.applications[app_id]
            if app_id in self.ssh_credentials:
                del self.ssh_credentials[app_id]

            # Save changes to storage
            self._save_applications()
            return True
        return False

    def check_connection_status(self, app_id: str) -> Dict[str, Any]:
        """
        Check if server is online/offline
        Returns connection status and updates application
        """
        app = self.applications.get(app_id)
        if not app:
            raise ValueError(f"Application {app_id} not found")

        ssh = None
        connection_result = {
            'app_id': app_id,
            'status': 'offline',
            'message': '',
            'checked_at': datetime.utcnow().isoformat()
        }

        try:
            # Try to establish SSH connection
            ssh = self._get_ssh_connection(app_id)

            # Run a simple command to verify connection
            stdin, stdout, stderr = ssh.exec_command('echo "ping"', timeout=5)
            response = stdout.read().decode().strip()

            if response == 'ping':
                connection_result['status'] = 'online'
                connection_result['message'] = 'Server is reachable'
                app['connectionStatus'] = 'online'
            else:
                connection_result['status'] = 'offline'
                connection_result['message'] = 'Server did not respond correctly'
                app['connectionStatus'] = 'offline'

        except Exception as e:
            connection_result['status'] = 'offline'
            connection_result['message'] = str(e)
            app['connectionStatus'] = 'offline'
            print(f"Connection check failed: {str(e)}")

        finally:
            if ssh:
                ssh.close()

        app['lastConnectionCheck'] = connection_result['checked_at']
        self._save_applications()

        return connection_result

    def refresh_application(self, app_id: str) -> Dict[str, Any]:
        """Refresh application - re-scan Nginx configuration"""

        app = self.applications.get(app_id)
        if not app:
            raise ValueError(f"Application {app_id} not found")

        # Re-run Nginx scan
        app['status'] = 'scanning'

        try:
            self._scan_nginx_configuration(app_id)
            app['status'] = 'active'
            app['connectionStatus'] = 'online'
        except Exception as e:
            app['status'] = 'error'
            app['errorMessage'] = str(e)
            app['connectionStatus'] = 'offline'

        app['lastUpdated'] = datetime.utcnow().isoformat()
        self._save_applications()

        return app

    def update_field_encryption(self, app_id: str, field_id: int, field_type: str, encryption_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update encryption settings for a specific field and sync to server"""

        app = self.applications.get(app_id)
        if not app:
            raise ValueError(f"Application {app_id} not found")

        # Update field in local data
        fields_key = 'inputFields' if field_type == 'input' else 'outputFields'
        fields = app['fieldData'][fields_key]

        field = next((f for f in fields if f['id'] == field_id), None)
        if not field:
            raise ValueError(f"Field {field_id} not found")

        # Update field properties
        field['encrypted'] = encryption_data.get('encrypted', field['encrypted'])
        field['encryptionType'] = encryption_data.get('encryptionType', field['encryptionType'])
        field['encryptionSide'] = encryption_data.get('encryptionSide', field['encryptionSide'])

        # Recalculate statistics
        self._calculate_statistics(app_id)

        try:
            # Sync changes to server
            self._update_quantumguard_yaml_on_server(app_id)
            app['lastUpdated'] = datetime.utcnow().isoformat()
            print(f"✓ Field {field['fieldName']} updated on server")
        except Exception as e:
            print(f"Warning: Could not sync to server: {str(e)}")

        return field

    def update_layer_encryption(self, app_id: str, layer_id: str, encryption_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update encryption settings for a layer and sync to server"""

        app = self.applications.get(app_id)
        if not app:
            raise ValueError(f"Application {app_id} not found")

        if layer_id not in app['layers']:
            raise ValueError(f"Layer {layer_id} not found")

        # Map encryption type to layer status
        encryption_type = encryption_data.get('encryptionType', '').lower()
        if 'kyber' in encryption_type:
            app['layers'][layer_id] = 'quantum-proof'
        elif encryption_type and encryption_type != 'none':
            app['layers'][layer_id] = 'secure'
        else:
            app['layers'][layer_id] = 'inactive'

        try:
            # If this is browser layer, update nginx configuration
            if layer_id == 'browser':
                self._update_nginx_config_on_server(app_id, encryption_data)

            # Update quantumguard.yaml
            self._update_quantumguard_yaml_on_server(app_id)

            app['lastUpdated'] = datetime.utcnow().isoformat()
            print(f"✓ Layer {layer_id} updated on server")
        except Exception as e:
            print(f"Warning: Could not sync to server: {str(e)}")

        return {'layer': layer_id, 'status': app['layers'][layer_id]}

    def _get_ssh_connection(self, app_id: str) -> paramiko.SSHClient:
        """Create SSH connection using stored credentials"""

        creds = self.ssh_credentials.get(app_id)
        if not creds:
            raise ValueError(f"No SSH credentials found for application {app_id}")

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        if creds['authMethod'] == 'password':
            ssh.connect(
                hostname=creds['host'],
                port=creds['port'],
                username=creds['username'],
                password=creds['password']
            )
        else:
            from io import StringIO
            private_key = paramiko.RSAKey.from_private_key(StringIO(creds['privateKey']))
            ssh.connect(
                hostname=creds['host'],
                port=creds['port'],
                username=creds['username'],
                pkey=private_key
            )

        return ssh

    def _update_quantumguard_yaml_on_server(self, app_id: str):
        """Write updated configuration back to quantumguard.yaml on server"""

        app = self.applications.get(app_id)
        if not app:
            raise ValueError(f"Application {app_id} not found")

        # Skip for demo application
        if app_id == 'demo-app-001':
            print("  (Demo application - skipping server sync)")
            return

        ssh = None
        try:
            ssh = self._get_ssh_connection(app_id)

            # Build YAML configuration from current app data
            yaml_config = {
                'application': {
                    'name': app['name'],
                    'framework': app['framework']
                },
                'layers': {}
            }

            # Add layer configurations
            for layer_name, layer_status in app['layers'].items():
                encryption_type = 'TLS 1.3'
                if layer_status == 'quantum-proof':
                    encryption_type = 'Kyber-768'
                elif layer_status == 'secure':
                    encryption_type = 'TLS 1.3' if layer_name == 'browser' else 'AES-256-GCM'

                yaml_config['layers'][layer_name] = {
                    'encryptionType': encryption_type,
                    'enabled': layer_status != 'inactive',
                    'status': layer_status
                }

            # Add input fields
            yaml_config['inputFields'] = []
            for field in app['fieldData']['inputFields']:
                yaml_config['inputFields'].append({
                    'name': field['fieldName'],
                    'type': field['fieldType'],
                    'page': field['page'],
                    'encrypted': field['encrypted'],
                    'encryptionType': field['encryptionType'],
                    'encryptionSide': field['encryptionSide']
                })

            # Add output fields
            yaml_config['outputFields'] = []
            for field in app['fieldData']['outputFields']:
                yaml_config['outputFields'].append({
                    'name': field['fieldName'],
                    'type': field['fieldType'],
                    'destination': field['destination'],
                    'encrypted': field['encrypted'],
                    'encryptionType': field['encryptionType'],
                    'encryptionSide': field['encryptionSide'],
                    'dataSize': field.get('dataSize', 'Unknown')
                })

            # Convert to YAML string
            yaml_content = yaml.dump(yaml_config, default_flow_style=False, sort_keys=False)

            # Write to server
            config_path = f"{app['appPath']}/{app['configFileName']}"
            temp_path = f"/tmp/quantumguard_{app_id}.yaml"

            # Create SFTP client
            sftp = ssh.open_sftp()

            # Write to temp file first
            with sftp.open(temp_path, 'w') as f:
                f.write(yaml_content)

            # Move to final location
            stdin, stdout, stderr = ssh.exec_command(f'mv {temp_path} {config_path}')
            stdout.channel.recv_exit_status()  # Wait for command to complete

            sftp.close()
            print(f"  → Updated {config_path}")

        except Exception as e:
            raise Exception(f"Failed to update YAML on server: {str(e)}")
        finally:
            if ssh:
                ssh.close()

    def _update_nginx_config_on_server(self, app_id: str, encryption_data: Dict[str, Any]):
        """Update nginx SSL/TLS configuration on server"""

        app = self.applications.get(app_id)
        if not app:
            raise ValueError(f"Application {app_id} not found")

        # Skip for demo application or non-nginx servers
        if app_id == 'demo-app-001' or app['webServer'] != 'nginx':
            print("  (Skipping nginx config update)")
            return

        ssh = None
        try:
            ssh = self._get_ssh_connection(app_id)

            encryption_type = encryption_data.get('encryptionType', '')

            # Determine TLS protocols based on encryption type
            if 'kyber' in encryption_type.lower():
                ssl_protocols = "TLSv1.3"
                ssl_ciphers = "TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256"
            elif encryption_type == 'TLS 1.3':
                ssl_protocols = "TLSv1.3"
                ssl_ciphers = "TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256"
            elif encryption_type == 'TLS 1.2':
                ssl_protocols = "TLSv1.2 TLSv1.3"
                ssl_ciphers = "HIGH:!aNULL:!MD5"
            else:
                return

            # Find nginx config file for this application
            # This is simplified - in production, you'd need to identify the specific server block
            stdin, stdout, stderr = ssh.exec_command('find /etc/nginx -name "*.conf" -type f')
            config_files = stdout.read().decode().strip().split('\n')

            # For POC, we'll create a backup and show the command
            print(f"  → Would update nginx config with:")
            print(f"     ssl_protocols {ssl_protocols};")
            print(f"     ssl_ciphers {ssl_ciphers};")
            print(f"  → Reload nginx: sudo nginx -s reload")

            # Note: Actual implementation would:
            # 1. Read the specific nginx config file
            # 2. Update ssl_protocols and ssl_ciphers directives
            # 3. Test config: nginx -t
            # 4. Reload nginx: nginx -s reload

        except Exception as e:
            raise Exception(f"Failed to update nginx config: {str(e)}")
        finally:
            if ssh:
                ssh.close()

    def update_nginx_site_ssl(
        self,
        app_id: str,
        site_name: str,
        certificate_path: str,
        key_path: str,
        cert_config: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update SSL configuration for a specific Nginx site
        Handles symlinks properly by updating sites-available
        """

        app = self.applications.get(app_id)
        if not app:
            raise ValueError(f"Application {app_id} not found")

        # Skip for demo application or non-nginx servers
        if app_id == 'demo-app-001' or app['webServer'] != 'nginx':
            print("  (Skipping nginx site SSL update for demo/non-nginx)")
            return False

        ssh = None
        try:
            ssh = self._get_ssh_connection(app_id)

            # Prepare certificate paths
            cert_paths = {
                'certificate_path': certificate_path,
                'key_path': key_path
            }

            # Use the nginx_manager to update the site configuration
            success = nginx_manager.update_site_ssl_config(
                ssh,
                site_name,
                cert_paths,
                cert_config
            )

            if success:
                # Refresh the Nginx sites information in the application
                nginx_sites = nginx_manager.scan_all_nginx_sites(ssh)
                if 'webServerConfig' not in app:
                    app['webServerConfig'] = {}
                app['webServerConfig']['nginx_sites'] = nginx_sites
                app['lastUpdated'] = datetime.utcnow().isoformat()
                self._save_applications()

            return success

        except Exception as e:
            print(f"Failed to update nginx site SSL: {str(e)}")
            return False
        finally:
            if ssh:
                ssh.close()

    def _load_applications(self):
        """Load applications from JSON file"""
        try:
            if os.path.exists(self.applications_file):
                with open(self.applications_file, 'r') as f:
                    self.applications = json.load(f)
                print(f"✓ Loaded {len(self.applications)} applications from storage")

            if os.path.exists(self.credentials_file):
                with open(self.credentials_file, 'r') as f:
                    self.ssh_credentials = json.load(f)
        except Exception as e:
            print(f"Warning: Could not load applications: {e}")
            self.applications = {}
            self.ssh_credentials = {}

    def _save_applications(self):
        """Save applications to JSON file"""
        try:
            with open(self.applications_file, 'w') as f:
                json.dump(self.applications, f, indent=2)

            with open(self.credentials_file, 'w') as f:
                json.dump(self.ssh_credentials, f, indent=2)

            print(f"✓ Saved {len(self.applications)} applications to storage")
        except Exception as e:
            print(f"Error saving applications: {e}")

    def _create_demo_application(self):
        """Create a demo application for demonstration purposes"""

        app_id = 'demo-app-001'

        demo_app = {
            'id': app_id,
            'name': 'Demo E-commerce Application',
            'url': 'https://demo-shop.example.com',
            'description': 'Demonstration application with quantum-ready encryption',
            'icon': '🛍️',
            'server': 'demo.server.local:22',
            'webServer': 'nginx',
            'framework': 'react',
            'status': 'active',
            'ssh': {
                'host': 'demo.server.local',
                'port': 22,
                'username': 'demo',
                'authMethod': 'key',
            },
            'appPath': '/var/www/demo-shop',
            'configFileName': 'quantumguard.yaml',
            'createdAt': datetime.utcnow().isoformat(),
            'lastUpdated': datetime.utcnow().isoformat(),
            'inputFields': 5,
            'outputFields': 6,
            'encryptedFields': 10,
            'quantumProof': 3,
            'layers': {
                'browser': 'secure',          # TLS 1.3
                'frontend': 'quantum-proof',   # Kyber-768
                'backend': 'secure'            # AES-256-GCM
            },
            'fieldData': {
                'inputFields': [
                    {
                        'id': 1,
                        'fieldName': 'username',
                        'fieldType': 'text',
                        'page': '/login',
                        'encrypted': True,
                        'encryptionType': 'TLS 1.3',
                        'encryptionSide': 'client',
                        'timestamp': datetime.utcnow().isoformat()
                    },
                    {
                        'id': 2,
                        'fieldName': 'password',
                        'fieldType': 'password',
                        'page': '/login',
                        'encrypted': True,
                        'encryptionType': 'Kyber-768',
                        'encryptionSide': 'client',
                        'timestamp': datetime.utcnow().isoformat()
                    },
                    {
                        'id': 3,
                        'fieldName': 'email',
                        'fieldType': 'email',
                        'page': '/register',
                        'encrypted': True,
                        'encryptionType': 'Kyber-768',
                        'encryptionSide': 'client',
                        'timestamp': datetime.utcnow().isoformat()
                    },
                    {
                        'id': 4,
                        'fieldName': 'creditCard',
                        'fieldType': 'text',
                        'page': '/checkout',
                        'encrypted': True,
                        'encryptionType': 'Kyber-768',
                        'encryptionSide': 'client',
                        'timestamp': datetime.utcnow().isoformat()
                    },
                    {
                        'id': 5,
                        'fieldName': 'address',
                        'fieldType': 'textarea',
                        'page': '/checkout',
                        'encrypted': True,
                        'encryptionType': 'AES-256-GCM',
                        'encryptionSide': 'server',
                        'timestamp': datetime.utcnow().isoformat()
                    }
                ],
                'outputFields': [
                    {
                        'id': 1,
                        'fieldName': 'userProfile',
                        'fieldType': 'object',
                        'destination': 'Database',
                        'encrypted': True,
                        'encryptionType': 'AES-256-GCM',
                        'encryptionSide': 'server',
                        'dataSize': '2.3 KB'
                    },
                    {
                        'id': 2,
                        'fieldName': 'paymentInfo',
                        'fieldType': 'object',
                        'destination': 'Database',
                        'encrypted': True,
                        'encryptionType': 'Kyber-768',
                        'encryptionSide': 'server',
                        'dataSize': '512 B'
                    },
                    {
                        'id': 3,
                        'fieldName': 'orderHistory',
                        'fieldType': 'array',
                        'destination': 'Database',
                        'encrypted': True,
                        'encryptionType': 'AES-256-GCM',
                        'encryptionSide': 'server',
                        'dataSize': '45.7 KB'
                    },
                    {
                        'id': 4,
                        'fieldName': 'analyticsReport.pdf',
                        'fieldType': 'file',
                        'destination': 'User Download',
                        'encrypted': True,
                        'encryptionType': 'AES-256-GCM',
                        'encryptionSide': 'client',
                        'dataSize': '1.2 MB'
                    },
                    {
                        'id': 5,
                        'fieldName': 'monthlyReport.xlsx',
                        'fieldType': 'file',
                        'destination': 'User Download',
                        'encrypted': True,
                        'encryptionType': 'AES-256-GCM',
                        'encryptionSide': 'server',
                        'dataSize': '850 KB'
                    },
                    {
                        'id': 6,
                        'fieldName': 'sessionToken',
                        'fieldType': 'string',
                        'destination': 'Client',
                        'encrypted': True,
                        'encryptionType': 'Kyber-768',
                        'encryptionSide': 'server',
                        'dataSize': '128 B'
                    }
                ]
            },
            'webServerConfig': {
                'ssl_enabled': True,
                'tls_version': 'TLSv1.3',
                'certificate_path': '/etc/ssl/certs/demo-shop.crt',
                'ciphers': ['TLS_AES_256_GCM_SHA384', 'TLS_CHACHA20_POLY1305_SHA256']
            },
            'certificateConfig': {
                'domain': 'demo-shop.example.com',
                'validationLevel': 'OV',
                'coverage': 'wildcard',
                'keyAlgorithm': 'RSA',
                'tlsVersion': 'TLS 1.3',
                'cipherPreference': 'AES-GCM',
                'certificatePath': '/etc/ssl/certs/demo-shop.crt',
                'keyPath': '/etc/ssl/private/demo-shop.key',
                'deployedAt': datetime.utcnow().isoformat(),
                'status': 'active'
            },
            'lastCertificateUpdate': datetime.utcnow().isoformat()
        }

        self.applications[app_id] = demo_app
        print(f"✓ Demo application created: {demo_app['name']}")

        # Save demo application to storage
        self._save_applications()


# Global instance
application_manager = ApplicationManager()
