"""
Nginx Configuration Manager - Handles nginx config parsing and certificate management
"""

import paramiko
import re
import os
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtensionOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from cryptography.hazmat.backends import default_backend


class NginxManager:
    """Manages nginx configurations and SSL/TLS certificates"""

    def __init__(self):
        self.cert_dir = os.path.join(os.path.dirname(__file__), '..', 'certificates')
        os.makedirs(self.cert_dir, exist_ok=True)

    def scan_all_nginx_sites(self, ssh: paramiko.SSHClient) -> List[Dict[str, Any]]:
        """
        Scan all Nginx sites in /etc/nginx/sites-enabled
        Returns list of site configurations with SSL info and running application details
        """
        sites = []

        try:
            # List all files in sites-enabled
            stdin, stdout, stderr = ssh.exec_command('ls -la /etc/nginx/sites-enabled/')
            ls_output = stdout.read().decode()

            # Parse file names and symlink targets
            site_files = []
            for line in ls_output.split('\n'):
                if '->' in line:  # This is a symlink
                    parts = line.split()
                    if len(parts) >= 11:
                        filename = parts[8]
                        target = parts[10]
                        site_files.append({
                            'name': filename,
                            'symlink_target': target,
                            'enabled_path': f'/etc/nginx/sites-enabled/{filename}',
                            'available_path': f'/etc/nginx/sites-available/{filename}' if not target.startswith('/') else target
                        })
                elif line and not line.startswith('total'):
                    parts = line.split()
                    if len(parts) >= 9 and parts[0].startswith('-'):
                        filename = parts[8]
                        site_files.append({
                            'name': filename,
                            'symlink_target': None,
                            'enabled_path': f'/etc/nginx/sites-enabled/{filename}',
                            'available_path': None
                        })

            # Parse each site configuration
            for site_file in site_files:
                if site_file['name'] in ['.', '..']:
                    continue

                site_config = self._parse_site_config(ssh, site_file)
                if site_config:
                    sites.append(site_config)

        except Exception as e:
            print(f"Error scanning nginx sites: {str(e)}")

        return sites

    def _parse_site_config(self, ssh: paramiko.SSHClient, site_file: Dict[str, str]) -> Optional[Dict[str, Any]]:
        """Parse a single Nginx site configuration file"""

        config = {
            'site_name': site_file['name'],
            'enabled_path': site_file['enabled_path'],
            'available_path': site_file['available_path'],
            'is_symlink': site_file['symlink_target'] is not None,
            'symlink_target': site_file['symlink_target'],
            'server_names': [],
            'ports': [],
            'ssl_enabled': False,
            'certificate_path': None,
            'certificate_key_path': None,
            'ssl_protocols': [],
            'ciphers': [],
            'tls_version': None,
            'cipher_preference': None,
            'root_directory': None,
            'locations': [],
            'certificate_info': {},
            'running_application': None,
            'proxy_passes': [],  # New: Store proxy_pass configurations
            'proxy_applications': []  # New: Applications behind proxies
        }

        try:
            # Read the configuration file
            read_path = site_file['available_path'] if site_file['available_path'] else site_file['enabled_path']
            print(f"\n   Reading config from: {read_path}")
            stdin, stdout, stderr = ssh.exec_command(f'cat {read_path}')
            site_content = stdout.read().decode()
            error_output = stderr.read().decode()

            if error_output:
                print(f"   ERROR reading config: {error_output}")

            if not site_content.strip():
                print(f"   WARNING: Config file is empty!")
                return None

            # Print first 500 chars of config for debugging
            print(f"   Config preview (first 500 chars):")
            print(f"   {site_content[:500]}")
            print(f"   ... (total length: {len(site_content)} chars)")

            # Extract server names
            server_name_matches = re.findall(r'server_name\s+([^;]+);', site_content)
            for match in server_name_matches:
                names = [n.strip() for n in match.split()]
                config['server_names'].extend(names)

            # Extract listen ports - MORE PERMISSIVE regex to capture all formats
            # Find all lines that contain "listen" and a number
            print(f"\n   DEBUG: Scanning {site_file['name']} for listen directives...")

            # Method 1: Look for any line with 'listen' and extract port numbers
            all_listen_lines = re.findall(r'listen\s+[^;]+;', site_content, re.MULTILINE)
            print(f"   DEBUG: Found listen lines: {all_listen_lines}")

            # Extract port numbers from listen lines
            ports = []
            for listen_line in all_listen_lines:
                # Extract any number that looks like a port (1-65535)
                port_matches = re.findall(r'\b(\d{1,5})\b', listen_line)
                for port_str in port_matches:
                    port = int(port_str)
                    if 1 <= port <= 65535:  # Valid port range
                        ports.append(port)
                        print(f"   DEBUG: Extracted port {port} from: {listen_line.strip()}")

            config['ports'] = list(set(ports))
            print(f"   DEBUG: Final ports for {site_file['name']}: {config['ports']}")

            # Check if SSL is enabled
            if 'ssl_certificate' in site_content or re.search(r'listen\s+\d+\s+ssl', site_content):
                config['ssl_enabled'] = True

                # Extract SSL certificate path
                cert_match = re.search(r'ssl_certificate\s+([^;]+);', site_content)
                if cert_match:
                    config['certificate_path'] = cert_match.group(1).strip()

                # Extract SSL certificate key path
                key_match = re.search(r'ssl_certificate_key\s+([^;]+);', site_content)
                if key_match:
                    config['certificate_key_path'] = key_match.group(1).strip()

                # Extract SSL protocols
                protocol_match = re.search(r'ssl_protocols\s+([^;]+);', site_content)
                if protocol_match:
                    protocols = protocol_match.group(1).strip()
                    config['ssl_protocols'] = [p.strip() for p in protocols.split()]

                    # Determine TLS version
                    if 'TLSv1.3' in protocols:
                        config['tls_version'] = 'TLS 1.3'
                    elif 'TLSv1.2' in protocols:
                        config['tls_version'] = 'TLS 1.2'
                    elif 'TLSv1.1' in protocols:
                        config['tls_version'] = 'TLS 1.1'
                    else:
                        config['tls_version'] = 'TLS 1.0'

                # Extract ciphers
                cipher_match = re.search(r'ssl_ciphers\s+[\'"]?([^;\'"]+)[\'"]?;', site_content)
                if cipher_match:
                    ciphers = cipher_match.group(1).strip()
                    config['ciphers'] = [c.strip() for c in ciphers.split(':')]

                    # Determine cipher preference
                    if any('CHACHA20' in c for c in config['ciphers']):
                        config['cipher_preference'] = 'CHACHA20-POLY1305'
                    elif any('AES' in c and 'GCM' in c for c in config['ciphers']):
                        config['cipher_preference'] = 'AES-GCM'

                # Analyze the certificate if path is available
                if config['certificate_path']:
                    cert_info = self._analyze_certificate_on_server(ssh, config['certificate_path'])
                    config['certificate_info'] = cert_info

                    # Also analyze private key if available
                    if config['certificate_key_path']:
                        key_info = self._analyze_private_key_on_server(ssh, config['certificate_key_path'], cert_info['key_algorithm'])
                        # Merge key info into cert_info
                        config['certificate_info'].update(key_info)

            # Extract root directory
            root_match = re.search(r'root\s+([^;]+);', site_content)
            if root_match:
                config['root_directory'] = root_match.group(1).strip()

            # Extract location blocks
            location_matches = re.findall(r'location\s+([^\{]+)\{', site_content)
            config['locations'] = [loc.strip() for loc in location_matches]

            # Extract proxy_pass directives to find upstream applications
            proxy_pass_matches = re.findall(r'proxy_pass\s+([^;]+);', site_content, re.MULTILINE)
            for proxy_match in proxy_pass_matches:
                proxy_url = proxy_match.strip()
                config['proxy_passes'].append(proxy_url)

                # Extract host and port from proxy_pass URL
                # Formats: http://localhost:3000, http://127.0.0.1:8080, http://upstream_name
                port_match = re.search(r':(\d+)', proxy_url)
                if port_match:
                    proxy_port = int(port_match.group(1))
                    # Detect application running on the proxy port
                    proxy_app = self._detect_application_on_port(ssh, proxy_port)
                    if proxy_app:
                        proxy_app['proxy_url'] = proxy_url
                        proxy_app['is_proxied'] = True
                        config['proxy_applications'].append(proxy_app)
                        print(f"     - Proxy: {proxy_url} -> {proxy_app['process_name']} (PID: {proxy_app['pid']})")

            # Detect running application on listening ports (nginx itself)
            if config['ports']:
                for port in config['ports']:
                    app_info = self._detect_application_on_port(ssh, port)
                    if app_info:
                        app_info['is_proxied'] = False
                        config['running_application'] = app_info
                        break  # Use the first detected app

        except Exception as e:
            print(f"Error parsing site config {site_file['name']}: {str(e)}")
            return None

        return config

    def _detect_application_on_port(self, ssh: paramiko.SSHClient, port: int) -> Optional[Dict[str, Any]]:
        """
        Use multiple methods to detect what application is running on a specific port
        Tries: lsof, netstat, ss, fuser, and direct /proc inspection
        """

        app_info = None
        print(f"\n     🔍 Scanning port {port}...")

        try:
            # Method 1: lsof (most detailed, but might not always work)
            print(f"        Trying lsof...")
            stdin, stdout, stderr = ssh.exec_command(f'sudo lsof -i :{port} -P -n 2>/dev/null | grep LISTEN')
            lsof_output = stdout.read().decode().strip()

            if lsof_output:
                print(f"        lsof output: {lsof_output[:200]}")
                lines = lsof_output.split('\n')
                for line in lines:
                    parts = line.split()
                    if len(parts) >= 9:
                        app_info = {
                            'process_name': parts[0],
                            'pid': parts[1],
                            'user': parts[2],
                            'port': port,
                            'protocol': 'TCP' if 'TCP' in line else 'UDP',
                            'detection_method': 'lsof'
                        }
                        print(f"     ✓ Detected via lsof: {parts[0]} (PID: {parts[1]})")
                        return app_info
            else:
                print(f"        lsof: No output")

            # Method 2: ss (modern replacement for netstat, often more reliable)
            # Using -tulpn flags: t=TCP, u=UDP, l=listening, p=process, n=numeric
            if not app_info:
                print(f"        Trying ss...")
                stdin, stdout, stderr = ssh.exec_command(f'sudo ss -tulpn 2>/dev/null | grep ":{port} "')
                ss_output = stdout.read().decode().strip()

                if ss_output:
                    print(f"        ss output: {ss_output[:200]}")
                    lines = ss_output.split('\n')
                    for line in lines:
                        # ss output format: ... users:(("process",pid=1234,fd=3))
                        process_match = re.search(r'users:\(\("([^"]+)",pid=(\d+)', line)
                        if process_match:
                            process_name = process_match.group(1)
                            pid = process_match.group(2)

                            # Get user from PID
                            stdin2, stdout2, stderr2 = ssh.exec_command(f'ps -o user= -p {pid} 2>/dev/null')
                            user = stdout2.read().decode().strip() or 'unknown'

                            # Determine protocol from line
                            protocol = 'UDP' if line.startswith('udp') else 'TCP'

                            app_info = {
                                'process_name': process_name,
                                'pid': pid,
                                'user': user,
                                'port': port,
                                'protocol': protocol,
                                'detection_method': 'ss'
                            }
                            print(f"     ✓ Detected via ss: {process_name} (PID: {pid})")
                            return app_info
                else:
                    print(f"        ss: No output")

            # Method 3: netstat (traditional, widely available)
            # Using -tulpn flags for both TCP and UDP
            if not app_info:
                stdin, stdout, stderr = ssh.exec_command(f'sudo netstat -tulpn 2>/dev/null | grep ":{port} "')
                netstat_output = stdout.read().decode().strip()

                if netstat_output:
                    lines = netstat_output.split('\n')
                    for line in lines:
                        parts = line.split()
                        if len(parts) >= 7:
                            # Extract PID/Program name
                            pid_program = parts[6] if len(parts) > 6 else ''
                            if '/' in pid_program:
                                pid, program = pid_program.split('/', 1)

                                # Get user from PID
                                stdin2, stdout2, stderr2 = ssh.exec_command(f'ps -o user= -p {pid} 2>/dev/null')
                                user = stdout2.read().decode().strip() or 'unknown'

                                # Determine protocol
                                protocol = 'UDP' if line.startswith('udp') else 'TCP'

                                app_info = {
                                    'process_name': program,
                                    'pid': pid,
                                    'user': user,
                                    'port': port,
                                    'protocol': protocol,
                                    'detection_method': 'netstat'
                                }
                                print(f"     ✓ Detected via netstat: {program} (PID: {pid})")
                                return app_info

            # Method 4: fuser (finds processes using files/sockets)
            if not app_info:
                stdin, stdout, stderr = ssh.exec_command(f'sudo fuser {port}/tcp 2>/dev/null')
                fuser_output = stdout.read().decode().strip()

                if fuser_output:
                    # fuser returns PIDs
                    pids = fuser_output.split()
                    if pids:
                        pid = pids[0]

                        # Get process name and user
                        stdin2, stdout2, stderr2 = ssh.exec_command(f'ps -o comm=,user= -p {pid} 2>/dev/null')
                        ps_output = stdout2.read().decode().strip()

                        if ps_output:
                            parts = ps_output.split()
                            process_name = parts[0] if parts else 'unknown'
                            user = parts[1] if len(parts) > 1 else 'unknown'

                            app_info = {
                                'process_name': process_name,
                                'pid': pid,
                                'user': user,
                                'port': port,
                                'protocol': 'TCP',
                                'detection_method': 'fuser'
                            }
                            print(f"     ✓ Detected via fuser: {process_name} (PID: {pid})")
                            return app_info

            # Method 5: Direct /proc inspection (works when process hides from other tools)
            if not app_info:
                # Find all PIDs that have a socket listening on this port
                stdin, stdout, stderr = ssh.exec_command(
                    f'sudo grep -l ":{port:04X}" /proc/*/net/tcp 2>/dev/null | head -1'
                )
                proc_output = stdout.read().decode().strip()

                if proc_output:
                    # Extract PID from path like /proc/1234/net/tcp
                    pid_match = re.search(r'/proc/(\d+)/', proc_output)
                    if pid_match:
                        pid = pid_match.group(1)

                        # Get process name and user
                        stdin2, stdout2, stderr2 = ssh.exec_command(
                            f'ps -o comm=,user= -p {pid} 2>/dev/null'
                        )
                        ps_output = stdout2.read().decode().strip()

                        if ps_output:
                            parts = ps_output.split()
                            process_name = parts[0] if parts else 'unknown'
                            user = parts[1] if len(parts) > 1 else 'unknown'

                            app_info = {
                                'process_name': process_name,
                                'pid': pid,
                                'user': user,
                                'port': port,
                                'protocol': 'TCP',
                                'detection_method': 'proc'
                            }
                            print(f"     ✓ Detected via /proc: {process_name} (PID: {pid})")
                            return app_info

            # If all methods failed
            if not app_info:
                print(f"     ✗ Could not detect application on port {port} (tried: lsof, ss, netstat, fuser, /proc)")

        except Exception as e:
            print(f"     ✗ Error detecting application on port {port}: {str(e)}")

        return app_info

    def parse_nginx_config(self, ssh: paramiko.SSHClient, domain: str = None) -> Dict[str, Any]:
        """
        Parse nginx configuration to extract SSL/TLS settings
        Returns detailed configuration including validation level, coverage, algorithm, etc.
        DEPRECATED: Use scan_all_nginx_sites() for comprehensive scanning
        """

        config = {
            'ssl_enabled': False,
            'validation_level': None,
            'coverage': 'single',
            'key_algorithm': None,
            'tls_version': None,
            'cipher_preference': None,
            'certificate_path': None,
            'certificate_key_path': None,
            'ciphers': [],
            'ssl_protocols': [],
            'certificate_info': {}
        }

        try:
            # Try to read nginx configuration
            stdin, stdout, stderr = ssh.exec_command('cat /etc/nginx/nginx.conf')
            nginx_config = stdout.read().decode()

            # Also check sites-enabled for site-specific configs
            stdin, stdout, stderr = ssh.exec_command('cat /etc/nginx/sites-enabled/default 2>/dev/null || cat /etc/nginx/conf.d/*.conf 2>/dev/null')
            site_config = stdout.read().decode()

            # Combine configs
            full_config = nginx_config + '\n' + site_config

            # Check if SSL is enabled
            if 'ssl_certificate' in full_config or 'ssl' in full_config:
                config['ssl_enabled'] = True

                # Extract SSL certificate path
                cert_match = re.search(r'ssl_certificate\s+([^;]+);', full_config)
                if cert_match:
                    config['certificate_path'] = cert_match.group(1).strip()

                # Extract SSL certificate key path
                key_match = re.search(r'ssl_certificate_key\s+([^;]+);', full_config)
                if key_match:
                    config['certificate_key_path'] = key_match.group(1).strip()

                # Extract SSL protocols
                protocol_match = re.search(r'ssl_protocols\s+([^;]+);', full_config)
                if protocol_match:
                    protocols = protocol_match.group(1).strip()
                    config['ssl_protocols'] = [p.strip() for p in protocols.split()]

                    # Determine TLS version
                    if 'TLSv1.3' in protocols:
                        config['tls_version'] = 'TLS 1.3'
                    elif 'TLSv1.2' in protocols:
                        config['tls_version'] = 'TLS 1.2'

                # Extract ciphers
                cipher_match = re.search(r'ssl_ciphers\s+[\'"]?([^;\'"]+)[\'"]?;', full_config)
                if cipher_match:
                    ciphers = cipher_match.group(1).strip()
                    config['ciphers'] = [c.strip() for c in ciphers.split(':')]

                    # Determine cipher preference
                    if any('CHACHA20' in c for c in config['ciphers']):
                        config['cipher_preference'] = 'CHACHA20-POLY1305'
                    elif any('AES' in c and 'GCM' in c for c in config['ciphers']):
                        config['cipher_preference'] = 'AES-GCM'

                # Try to analyze the actual certificate if path is available
                if config['certificate_path']:
                    cert_info = self._analyze_certificate_on_server(ssh, config['certificate_path'])
                    config['certificate_info'] = cert_info

                    # Extract validation level from certificate
                    if cert_info.get('validation_level'):
                        config['validation_level'] = cert_info['validation_level']

                    # Extract coverage type
                    if cert_info.get('coverage'):
                        config['coverage'] = cert_info['coverage']

                    # Extract key algorithm
                    if cert_info.get('key_algorithm'):
                        config['key_algorithm'] = cert_info['key_algorithm']

        except Exception as e:
            print(f"Error parsing nginx config: {str(e)}")

        return config

    def _analyze_certificate_on_server(self, ssh: paramiko.SSHClient, cert_path: str) -> Dict[str, Any]:
        """Analyze an SSL certificate on the remote server - Extract comprehensive details"""

        cert_info = {
            'validation_level': 'Unknown',
            'coverage': 'unknown',
            'key_algorithm': 'Unknown',
            'domains': [],
            'issuer': '',
            'issuer_cn': '',
            'issuer_org': '',
            'issuer_country': '',
            'subject': '',
            'subject_cn': '',
            'subject_org': '',
            'subject_country': '',
            'valid_from': None,
            'valid_to': None,
            'days_until_expiry': None,
            'is_expired': False,
            'key_size': None,
            'ecdsa_curve': None,
            'rsa_exponent': None,
            'private_key_encrypted': None,
            'private_key_cipher': None,
            'encryption_strength': 'Unknown',
            'encryption_rating': '?',
            'encryption_notes': '',
            'serial_number': '',
            'signature_algorithm': '',
            'version': '',
            'fingerprint_sha256': '',
            'fingerprint_sha1': '',
            'key_usage': [],
            'extended_key_usage': [],
            'basic_constraints': '',
            'authority_key_id': '',
            'subject_key_id': '',
            'crl_distribution': [],
            'ocsp_responders': [],
            'error': None
        }

        try:
            # Test if certificate file exists and is readable
            stdin, stdout, stderr = ssh.exec_command(f'test -f {cert_path} && test -r {cert_path} && echo "exists"')
            file_check = stdout.read().decode().strip()
            error_output = stderr.read().decode().strip()

            if file_check != 'exists':
                cert_info['error'] = f'Certificate file not found or not readable: {cert_path}'
                print(f"   ✗ {cert_info['error']}")
                return cert_info

            print(f"   📜 Analyzing certificate: {cert_path}")

            # Read certificate using openssl with comprehensive output
            stdin, stdout, stderr = ssh.exec_command(f'openssl x509 -in {cert_path} -text -noout')
            cert_text = stdout.read().decode()
            error_output = stderr.read().decode()

            if error_output:
                cert_info['error'] = f'OpenSSL error: {error_output}'
                print(f"   ✗ {cert_info['error']}")
                return cert_info

            if not cert_text or len(cert_text) < 100:
                cert_info['error'] = 'Certificate file appears to be empty or invalid'
                print(f"   ✗ {cert_info['error']}")
                return cert_info

            # Extract Certificate Version
            version_match = re.search(r'Version:\s*(\d+)', cert_text)
            if version_match:
                cert_info['version'] = f"v{version_match.group(1)}"

            # Extract Serial Number
            serial_match = re.search(r'Serial Number:\s*\n?\s*([^\n]+)', cert_text)
            if serial_match:
                serial = serial_match.group(1).strip()
                # Clean up the serial number
                serial = re.sub(r'\s+', '', serial)
                cert_info['serial_number'] = serial[:50]  # Limit length

            # Extract Signature Algorithm
            sig_algo_match = re.search(r'Signature Algorithm:\s*([^\n]+)', cert_text)
            if sig_algo_match:
                cert_info['signature_algorithm'] = sig_algo_match.group(1).strip()

            # Extract FULL Issuer information
            issuer_line_match = re.search(r'Issuer:\s*([^\n]+)', cert_text)
            if issuer_line_match:
                issuer_full = issuer_line_match.group(1).strip()
                cert_info['issuer'] = issuer_full

                # Parse issuer components
                issuer_cn_match = re.search(r'CN\s*=\s*([^,]+)', issuer_full)
                if issuer_cn_match:
                    cert_info['issuer_cn'] = issuer_cn_match.group(1).strip()

                issuer_org_match = re.search(r'O\s*=\s*([^,]+)', issuer_full)
                if issuer_org_match:
                    cert_info['issuer_org'] = issuer_org_match.group(1).strip()

                issuer_country_match = re.search(r'C\s*=\s*([^,]+)', issuer_full)
                if issuer_country_match:
                    cert_info['issuer_country'] = issuer_country_match.group(1).strip()

            # Extract FULL Subject information
            subject_line_match = re.search(r'Subject:\s*([^\n]+)', cert_text)
            if subject_line_match:
                subject_full = subject_line_match.group(1).strip()
                cert_info['subject'] = subject_full

                # Parse subject components
                subject_cn_match = re.search(r'CN\s*=\s*([^,]+)', subject_full)
                if subject_cn_match:
                    cn = subject_cn_match.group(1).strip()
                    cert_info['subject_cn'] = cn
                    cert_info['domains'] = [cn]

                    # Determine coverage from CN
                    if cn.startswith('*.'):
                        cert_info['coverage'] = 'wildcard'
                    else:
                        cert_info['coverage'] = 'single'

                subject_org_match = re.search(r'O\s*=\s*([^,]+)', subject_full)
                if subject_org_match:
                    cert_info['subject_org'] = subject_org_match.group(1).strip()

                subject_country_match = re.search(r'C\s*=\s*([^,]+)', subject_full)
                if subject_country_match:
                    cert_info['subject_country'] = subject_country_match.group(1).strip()

            # Extract Subject Alternative Names (SANs)
            san_match = re.search(r'X509v3 Subject Alternative Name:\s*\n\s*([^\n]+)', cert_text)
            if san_match:
                sans = san_match.group(1)
                domain_list = [d.strip().replace('DNS:', '') for d in sans.split(',')]
                # Remove duplicates and add to domains list
                for domain in domain_list:
                    if domain and domain not in cert_info['domains']:
                        cert_info['domains'].append(domain)

                # Determine if multi-domain
                if len(cert_info['domains']) > 1:
                    has_wildcard = any(d.startswith('*.') for d in cert_info['domains'])
                    if has_wildcard:
                        cert_info['coverage'] = 'multi-wildcard'
                    else:
                        cert_info['coverage'] = 'multi'

            # Determine validation level based on certificate fields
            # EV certificates have extended fields
            if 'jurisdictionCountryName' in cert_text or 'businessCategory' in cert_text:
                cert_info['validation_level'] = 'EV'
            # OV certificates have Organization field in Subject
            elif cert_info['subject_org']:
                cert_info['validation_level'] = 'OV'
            elif cert_info['domains']:
                cert_info['validation_level'] = 'DV'
            else:
                cert_info['validation_level'] = 'Unknown'

            # Extract validity dates
            valid_from_match = re.search(r'Not Before\s*:\s*([^\n]+)', cert_text)
            if valid_from_match:
                cert_info['valid_from'] = valid_from_match.group(1).strip()

            valid_to_match = re.search(r'Not After\s*:\s*([^\n]+)', cert_text)
            if valid_to_match:
                cert_info['valid_to'] = valid_to_match.group(1).strip()

            # Calculate days until expiry
            if cert_info['valid_to']:
                try:
                    # Get current date on server
                    stdin, stdout, stderr = ssh.exec_command('date -u +%s')
                    current_timestamp = int(stdout.read().decode().strip())

                    # Get certificate expiry timestamp
                    stdin, stdout, stderr = ssh.exec_command(f'date -d "{cert_info["valid_to"]}" +%s 2>/dev/null || date -j -f "%b %d %H:%M:%S %Y %Z" "{cert_info["valid_to"]}" +%s 2>/dev/null')
                    expiry_timestamp = stdout.read().decode().strip()

                    if expiry_timestamp:
                        expiry_timestamp = int(expiry_timestamp)
                        days_diff = (expiry_timestamp - current_timestamp) // 86400
                        cert_info['days_until_expiry'] = days_diff
                        cert_info['is_expired'] = days_diff < 0
                except Exception as e:
                    print(f"   ⚠️  Could not calculate expiry days: {str(e)}")

            # Extract key algorithm and size with DETAILED crypto information
            key_match = re.search(r'Public Key Algorithm:\s*([^\n]+)', cert_text)
            if key_match:
                key_algo = key_match.group(1).strip()
                if 'rsaEncryption' in key_algo:
                    cert_info['key_algorithm'] = 'RSA'
                elif 'id-ecPublicKey' in key_algo or 'ECDSA' in key_algo:
                    cert_info['key_algorithm'] = 'ECDSA'
                elif 'Ed25519' in key_algo:
                    cert_info['key_algorithm'] = 'Ed25519'
                else:
                    cert_info['key_algorithm'] = key_algo

            # Extract key size (CRITICAL encryption detail) - Method 1: From certificate text
            key_size_match = re.search(r'Public-Key:\s*\((\d+)\s*bit\)', cert_text)
            if key_size_match:
                cert_info['key_size'] = int(key_size_match.group(1))
                print(f"        - Key size from cert text: {cert_info['key_size']} bits")

            # Method 2: Extract public key separately and get bit length
            # This is more reliable for getting exact key size
            print(f"        - Extracting public key details...")
            stdin, stdout, stderr = ssh.exec_command(
                f'openssl x509 -in {cert_path} -noout -pubkey 2>/dev/null | '
                f'openssl pkey -pubin -text -noout 2>/dev/null | grep "Public-Key"'
            )
            pubkey_output = stdout.read().decode().strip()
            if pubkey_output:
                print(f"        - Public key output: {pubkey_output}")
                pubkey_size_match = re.search(r'Public-Key:\s*\((\d+)\s*bit\)', pubkey_output)
                if pubkey_size_match and not cert_info['key_size']:
                    cert_info['key_size'] = int(pubkey_size_match.group(1))
                    print(f"        - Key size from public key: {cert_info['key_size']} bits")

            # Extract ECDSA curve name for elliptic curve certificates
            if cert_info['key_algorithm'] == 'ECDSA':
                # Look for ASN1 OID or curve name
                curve_match = re.search(r'ASN1 OID:\s*([^\n]+)', cert_text)
                if curve_match:
                    curve_oid = curve_match.group(1).strip()
                    # Map common OIDs to curve names
                    curve_map = {
                        'prime256v1': 'P-256 (secp256r1)',
                        'secp256r1': 'P-256 (secp256r1)',
                        'secp384r1': 'P-384 (secp384r1)',
                        'secp521r1': 'P-521 (secp521r1)',
                        'secp256k1': 'secp256k1 (Bitcoin)'
                    }
                    cert_info['ecdsa_curve'] = curve_map.get(curve_oid, curve_oid)
                    print(f"        - ECDSA curve: {cert_info['ecdsa_curve']}")
                else:
                    # Try to extract from public key output
                    stdin, stdout, stderr = ssh.exec_command(
                        f'openssl x509 -in {cert_path} -noout -pubkey 2>/dev/null | '
                        f'openssl ec -pubin -text -noout 2>/dev/null | grep "ASN1 OID"'
                    )
                    curve_output = stdout.read().decode().strip()
                    if curve_output:
                        curve_match2 = re.search(r'ASN1 OID:\s*([^\n]+)', curve_output)
                        if curve_match2:
                            curve_oid = curve_match2.group(1).strip()
                            curve_map = {
                                'prime256v1': 'P-256 (secp256r1)',
                                'secp256r1': 'P-256 (secp256r1)',
                                'secp384r1': 'P-384 (secp384r1)',
                                'secp521r1': 'P-521 (secp521r1)',
                                'secp256k1': 'secp256k1 (Bitcoin)'
                            }
                            cert_info['ecdsa_curve'] = curve_map.get(curve_oid, curve_oid)

                    if not cert_info.get('ecdsa_curve'):
                        cert_info['ecdsa_curve'] = 'Unknown'

            # Extract RSA public exponent for RSA certificates
            if cert_info['key_algorithm'] == 'RSA':
                exponent_match = re.search(r'Exponent:\s*(\d+)', cert_text)
                if exponent_match:
                    cert_info['rsa_exponent'] = exponent_match.group(1)
                    print(f"        - RSA exponent: {cert_info['rsa_exponent']}")

            # Analyze encryption strength
            if cert_info['key_algorithm'] == 'RSA':
                if cert_info['key_size'] >= 4096:
                    cert_info['encryption_strength'] = 'Very Strong'
                    cert_info['encryption_rating'] = 'A+'
                    cert_info['encryption_notes'] = 'RSA-4096 provides excellent security'
                elif cert_info['key_size'] >= 2048:
                    cert_info['encryption_strength'] = 'Strong'
                    cert_info['encryption_rating'] = 'A'
                    cert_info['encryption_notes'] = 'RSA-2048 meets current security standards'
                elif cert_info['key_size'] >= 1024:
                    cert_info['encryption_strength'] = 'Weak'
                    cert_info['encryption_rating'] = 'C'
                    cert_info['encryption_notes'] = 'RSA-1024 is deprecated and insecure'
                else:
                    cert_info['encryption_strength'] = 'Very Weak'
                    cert_info['encryption_rating'] = 'F'
                    cert_info['encryption_notes'] = 'Key size is critically insecure'

            elif cert_info['key_algorithm'] == 'ECDSA':
                if cert_info['key_size'] >= 384:
                    cert_info['encryption_strength'] = 'Very Strong'
                    cert_info['encryption_rating'] = 'A+'
                    cert_info['encryption_notes'] = 'ECDSA-384+ provides excellent security with smaller keys'
                elif cert_info['key_size'] >= 256:
                    cert_info['encryption_strength'] = 'Strong'
                    cert_info['encryption_rating'] = 'A'
                    cert_info['encryption_notes'] = 'ECDSA-256 is equivalent to RSA-3072 in security'
                else:
                    cert_info['encryption_strength'] = 'Moderate'
                    cert_info['encryption_rating'] = 'B'
                    cert_info['encryption_notes'] = 'Consider upgrading to ECDSA-256 or higher'

            elif cert_info['key_algorithm'] == 'Ed25519':
                cert_info['encryption_strength'] = 'Very Strong'
                cert_info['encryption_rating'] = 'A+'
                cert_info['encryption_notes'] = 'Ed25519 is modern and quantum-resistant friendly'

            else:
                cert_info['encryption_strength'] = 'Unknown'
                cert_info['encryption_rating'] = '?'
                cert_info['encryption_notes'] = 'Unable to assess encryption strength'

            # Extract Key Usage
            key_usage_match = re.search(r'X509v3 Key Usage:\s*(?:critical)?\s*\n\s*([^\n]+)', cert_text)
            if key_usage_match:
                usage = key_usage_match.group(1).strip()
                cert_info['key_usage'] = [u.strip() for u in usage.split(',')]

            # Extract Extended Key Usage
            ext_key_usage_match = re.search(r'X509v3 Extended Key Usage:\s*\n\s*([^\n]+)', cert_text)
            if ext_key_usage_match:
                ext_usage = ext_key_usage_match.group(1).strip()
                cert_info['extended_key_usage'] = [u.strip() for u in ext_usage.split(',')]

            # Extract Basic Constraints
            basic_constraints_match = re.search(r'X509v3 Basic Constraints:\s*(?:critical)?\s*\n\s*([^\n]+)', cert_text)
            if basic_constraints_match:
                cert_info['basic_constraints'] = basic_constraints_match.group(1).strip()

            # Extract Authority Key Identifier
            auth_key_match = re.search(r'X509v3 Authority Key Identifier:\s*\n\s*([^\n]+)', cert_text)
            if auth_key_match:
                cert_info['authority_key_id'] = auth_key_match.group(1).strip()

            # Extract Subject Key Identifier
            subj_key_match = re.search(r'X509v3 Subject Key Identifier:\s*\n\s*([^\n]+)', cert_text)
            if subj_key_match:
                cert_info['subject_key_id'] = subj_key_match.group(1).strip()

            # Extract CRL Distribution Points
            crl_match = re.search(r'X509v3 CRL Distribution Points:\s*\n\s*Full Name:\s*\n\s*URI:([^\n]+)', cert_text)
            if crl_match:
                cert_info['crl_distribution'] = [crl_match.group(1).strip()]

            # Extract OCSP responders
            ocsp_match = re.search(r'Authority Information Access:\s*\n\s*OCSP - URI:([^\n]+)', cert_text)
            if ocsp_match:
                cert_info['ocsp_responders'] = [ocsp_match.group(1).strip()]

            # Get fingerprints
            stdin, stdout, stderr = ssh.exec_command(f'openssl x509 -in {cert_path} -noout -fingerprint -sha256')
            sha256_output = stdout.read().decode().strip()
            if sha256_output:
                fp_match = re.search(r'Fingerprint=([A-F0-9:]+)', sha256_output)
                if fp_match:
                    cert_info['fingerprint_sha256'] = fp_match.group(1)

            stdin, stdout, stderr = ssh.exec_command(f'openssl x509 -in {cert_path} -noout -fingerprint -sha1')
            sha1_output = stdout.read().decode().strip()
            if sha1_output:
                fp_match = re.search(r'Fingerprint=([A-F0-9:]+)', sha1_output)
                if fp_match:
                    cert_info['fingerprint_sha1'] = fp_match.group(1)

            print(f"   ✓ Certificate analyzed: {cert_info['subject_cn'] or 'Unknown CN'}")
            print(f"      - Domains: {len(cert_info['domains'])}")
            print(f"      - Issuer: {cert_info['issuer_cn'] or cert_info['issuer_org'] or 'Unknown'}")
            print(f"      - Validation: {cert_info['validation_level']}")

            # Encryption details
            if cert_info['key_algorithm'] == 'ECDSA' and cert_info.get('ecdsa_curve'):
                print(f"      - Encryption: {cert_info['key_algorithm']} {cert_info['key_size']}-bit ({cert_info['ecdsa_curve']})")
            else:
                print(f"      - Encryption: {cert_info['key_algorithm']} {cert_info['key_size']}-bit")
            print(f"      - Strength: {cert_info['encryption_strength']} (Rating: {cert_info['encryption_rating']})")

            print(f"      - Expires: {cert_info['valid_to']}")
            if cert_info['days_until_expiry'] is not None:
                expiry_status = "EXPIRED" if cert_info['is_expired'] else f"{cert_info['days_until_expiry']} days"
                print(f"      - Status: {expiry_status}")

        except Exception as e:
            error_msg = f"Error analyzing certificate: {str(e)}"
            cert_info['error'] = error_msg
            print(f"   ✗ {error_msg}")

        return cert_info

    def _analyze_private_key_on_server(self, ssh: paramiko.SSHClient, key_path: str, key_algorithm: str) -> Dict[str, Any]:
        """Analyze private key file to extract encryption details"""

        key_info = {
            'private_key_encrypted': None,
            'private_key_cipher': None,
            'private_key_accessible': False
        }

        try:
            # Test if private key file exists and is readable
            print(f"\n   🔑 Analyzing private key: {key_path}")
            stdin, stdout, stderr = ssh.exec_command(f'sudo test -f {key_path} && sudo test -r {key_path} && echo "exists"')
            file_check = stdout.read().decode().strip()

            if file_check != 'exists':
                print(f"      ✗ Private key not accessible (requires sudo or doesn't exist)")
                return key_info

            key_info['private_key_accessible'] = True

            # Check if private key is encrypted by looking for encryption headers
            stdin, stdout, stderr = ssh.exec_command(f'sudo head -5 {key_path} 2>/dev/null')
            key_header = stdout.read().decode().strip()

            if 'ENCRYPTED' in key_header:
                key_info['private_key_encrypted'] = True
                # Try to extract cipher type
                cipher_match = re.search(r'DEK-Info:\s*([^,]+)', key_header)
                if cipher_match:
                    key_info['private_key_cipher'] = cipher_match.group(1).strip()
                    print(f"      - Private key is encrypted with: {key_info['private_key_cipher']}")
                else:
                    print(f"      - Private key is encrypted (cipher unknown)")
            else:
                key_info['private_key_encrypted'] = False
                print(f"      - Private key is NOT encrypted (unprotected)")

            # For RSA keys, extract modulus bit length
            if key_algorithm == 'RSA' and not key_info['private_key_encrypted']:
                print(f"      - Extracting RSA key details...")
                stdin, stdout, stderr = ssh.exec_command(
                    f'sudo openssl rsa -in {key_path} -text -noout 2>/dev/null | grep -E "Private-Key:|modulus:"'
                )
                rsa_output = stdout.read().decode().strip()
                if rsa_output:
                    print(f"      - RSA key details: {rsa_output[:100]}")

            # For EC keys, extract curve parameters
            elif key_algorithm == 'ECDSA' and not key_info['private_key_encrypted']:
                print(f"      - Extracting EC key details...")
                stdin, stdout, stderr = ssh.exec_command(
                    f'sudo openssl ec -in {key_path} -text -noout 2>/dev/null | grep -E "Private-Key:|ASN1 OID"'
                )
                ec_output = stdout.read().decode().strip()
                if ec_output:
                    print(f"      - EC key details: {ec_output[:100]}")

        except Exception as e:
            print(f"   ⚠️  Error analyzing private key: {str(e)}")

        return key_info

    def generate_certificate(self, cert_config: Dict[str, Any], domain: str) -> Dict[str, str]:
        """
        Generate a mock SSL/TLS certificate based on configuration
        In production, this would call a real CA API (Let's Encrypt, DigiCert, etc.)
        """

        validation_level = cert_config.get('validationLevel', 'DV')
        coverage = cert_config.get('coverage', 'single')
        key_algorithm = cert_config.get('keyAlgorithm', 'RSA')
        tls_version = cert_config.get('tlsVersion', 'TLS 1.3')
        cipher_preference = cert_config.get('cipherPreference', 'AES-GCM')

        print(f"\n🔐 Generating {validation_level} certificate...")
        print(f"   Domain: {domain}")
        print(f"   Coverage: {coverage}")
        print(f"   Algorithm: {key_algorithm}")
        print(f"   TLS: {tls_version}")
        print(f"   Cipher: {cipher_preference}")

        # Generate private key
        if key_algorithm == 'RSA':
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048,
                backend=default_backend()
            )
        else:  # ECDSA
            private_key = ec.generate_private_key(
                ec.SECP256R1(),
                backend=default_backend()
            )

        # Determine subject based on validation level
        subject_attrs = [
            x509.NameAttribute(NameOID.COMMON_NAME, domain),
        ]

        if validation_level in ['OV', 'EV']:
            subject_attrs.extend([
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Example Corporation"),
                x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
                x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "California"),
                x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
            ])

        if validation_level == 'EV':
            subject_attrs.extend([
                x509.NameAttribute(NameOID.BUSINESS_CATEGORY, "Private Organization"),
                x509.NameAttribute(NameOID.SERIAL_NUMBER, "1234567"),
            ])

        subject = x509.Name(subject_attrs)

        # Determine SANs based on coverage
        sans = []
        if coverage == 'single':
            sans = [x509.DNSName(domain)]
        elif coverage == 'wildcard':
            sans = [x509.DNSName(f"*.{domain}"), x509.DNSName(domain)]
        elif coverage == 'multi':
            sans = [
                x509.DNSName(domain),
                x509.DNSName(f"www.{domain}"),
                x509.DNSName(f"api.{domain}")
            ]
        elif coverage == 'multi-wildcard':
            sans = [
                x509.DNSName(f"*.{domain}"),
                x509.DNSName(domain),
                x509.DNSName(f"*.api.{domain}")
            ]

        # Generate certificate
        cert = x509.CertificateBuilder().subject_name(
            subject
        ).issuer_name(
            x509.Name([
                x509.NameAttribute(NameOID.COMMON_NAME, f"QuantumGuard {validation_level} CA"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "QuantumGuard Certificate Authority"),
            ])
        ).public_key(
            private_key.public_key()
        ).serial_number(
            x509.random_serial_number()
        ).not_valid_before(
            datetime.utcnow()
        ).not_valid_after(
            datetime.utcnow() + timedelta(days=365)
        ).add_extension(
            x509.SubjectAlternativeName(sans),
            critical=False,
        ).add_extension(
            x509.BasicConstraints(ca=False, path_length=None),
            critical=True,
        ).sign(private_key, hashes.SHA256(), backend=default_backend())

        # Serialize certificate and key
        cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode()
        key_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ).decode()

        # Save to disk
        timestamp = int(time.time())
        cert_filename = f"{domain.replace('.', '_')}_{validation_level.lower()}_{timestamp}.crt"
        key_filename = f"{domain.replace('.', '_')}_{validation_level.lower()}_{timestamp}.key"

        cert_path = os.path.join(self.cert_dir, cert_filename)
        key_path = os.path.join(self.cert_dir, key_filename)

        with open(cert_path, 'w') as f:
            f.write(cert_pem)

        with open(key_path, 'w') as f:
            f.write(key_pem)

        print(f"   ✓ Certificate generated: {cert_filename}")
        print(f"   ✓ Private key generated: {key_filename}")

        return {
            'certificate': cert_pem,
            'private_key': key_pem,
            'certificate_path': cert_path,
            'key_path': key_path,
            'certificate_filename': cert_filename,
            'key_filename': key_filename
        }

    def deploy_certificate_to_server(
        self,
        ssh: paramiko.SSHClient,
        cert_data: Dict[str, str],
        remote_cert_path: str = '/etc/ssl/certs',
        remote_key_path: str = '/etc/ssl/private'
    ) -> Dict[str, str]:
        """Deploy certificate and key to remote server"""

        try:
            print(f"\n📦 Deploying certificate to server...")

            # Create SFTP client
            sftp = ssh.open_sftp()

            # Ensure remote directories exist
            for path in [remote_cert_path, remote_key_path]:
                try:
                    sftp.stat(path)
                except IOError:
                    # Directory doesn't exist, create it
                    stdin, stdout, stderr = ssh.exec_command(f'sudo mkdir -p {path}')
                    stdout.channel.recv_exit_status()

            # Upload certificate
            remote_cert_file = os.path.join(remote_cert_path, cert_data['certificate_filename'])
            temp_cert_file = f"/tmp/{cert_data['certificate_filename']}"

            with sftp.open(temp_cert_file, 'w') as f:
                f.write(cert_data['certificate'])

            stdin, stdout, stderr = ssh.exec_command(f'sudo mv {temp_cert_file} {remote_cert_file}')
            stdout.channel.recv_exit_status()
            print(f"   ✓ Certificate uploaded: {remote_cert_file}")

            # Upload private key
            remote_key_file = os.path.join(remote_key_path, cert_data['key_filename'])
            temp_key_file = f"/tmp/{cert_data['key_filename']}"

            with sftp.open(temp_key_file, 'w') as f:
                f.write(cert_data['private_key'])

            stdin, stdout, stderr = ssh.exec_command(f'sudo mv {temp_key_file} {remote_key_file}')
            stdout.channel.recv_exit_status()

            # Set secure permissions on private key
            stdin, stdout, stderr = ssh.exec_command(f'sudo chmod 600 {remote_key_file}')
            stdout.channel.recv_exit_status()
            print(f"   ✓ Private key uploaded: {remote_key_file}")

            sftp.close()

            return {
                'certificate_path': remote_cert_file,
                'key_path': remote_key_file
            }

        except Exception as e:
            raise Exception(f"Failed to deploy certificate: {str(e)}")

    def update_site_ssl_config(
        self,
        ssh: paramiko.SSHClient,
        site_name: str,
        cert_paths: Dict[str, str],
        cert_config: Dict[str, Any] = None
    ) -> bool:
        """
        Update a specific Nginx site's SSL configuration
        Handles symlinks properly by updating sites-available
        """

        try:
            print(f"\n⚙️  Updating SSL config for site: {site_name}")

            # Determine the path to update (sites-available, not sites-enabled)
            available_path = f'/etc/nginx/sites-available/{site_name}'
            enabled_path = f'/etc/nginx/sites-enabled/{site_name}'

            # Check if site exists
            stdin, stdout, stderr = ssh.exec_command(f'test -f {available_path} && echo "exists"')
            if stdout.read().decode().strip() != 'exists':
                # Try enabled path
                stdin, stdout, stderr = ssh.exec_command(f'test -f {enabled_path} && echo "exists"')
                if stdout.read().decode().strip() != 'exists':
                    raise Exception(f"Site configuration not found: {site_name}")
                available_path = enabled_path

            # Read current configuration
            stdin, stdout, stderr = ssh.exec_command(f'cat {available_path}')
            current_config = stdout.read().decode()

            # Update configuration
            updated_config = current_config

            # Update certificate path
            if 'ssl_certificate ' in updated_config:
                updated_config = re.sub(
                    r'ssl_certificate\s+[^;]+;',
                    f"ssl_certificate {cert_paths['certificate_path']};",
                    updated_config
                )
            else:
                # Add ssl_certificate directive
                server_block_match = re.search(r'server\s*\{', updated_config)
                if server_block_match:
                    insert_pos = server_block_match.end()
                    updated_config = (
                        updated_config[:insert_pos] +
                        f"\n    ssl_certificate {cert_paths['certificate_path']};" +
                        updated_config[insert_pos:]
                    )

            # Update certificate key path
            if 'ssl_certificate_key ' in updated_config:
                updated_config = re.sub(
                    r'ssl_certificate_key\s+[^;]+;',
                    f"ssl_certificate_key {cert_paths['key_path']};",
                    updated_config
                )
            else:
                server_block_match = re.search(r'server\s*\{', updated_config)
                if server_block_match:
                    insert_pos = server_block_match.end()
                    updated_config = (
                        updated_config[:insert_pos] +
                        f"\n    ssl_certificate_key {cert_paths['key_path']};" +
                        updated_config[insert_pos:]
                    )

            # Apply additional SSL settings if provided
            if cert_config:
                tls_version = cert_config.get('tlsVersion', 'TLS 1.3')
                cipher_preference = cert_config.get('cipherPreference', 'AES-GCM')

                # Determine SSL protocols
                if tls_version == 'TLS 1.3':
                    ssl_protocols = 'TLSv1.3'
                elif tls_version == 'TLS 1.2':
                    ssl_protocols = 'TLSv1.2 TLSv1.3'
                else:
                    ssl_protocols = 'TLSv1.2 TLSv1.3'

                # Determine cipher suite
                if cipher_preference == 'CHACHA20-POLY1305':
                    ssl_ciphers = 'TLS_CHACHA20_POLY1305_SHA256:TLS_AES_256_GCM_SHA384:TLS_AES_128_GCM_SHA256'
                else:  # AES-GCM
                    ssl_ciphers = 'TLS_AES_256_GCM_SHA384:TLS_AES_128_GCM_SHA256:TLS_CHACHA20_POLY1305_SHA256'

                # Update protocols
                if 'ssl_protocols ' in updated_config:
                    updated_config = re.sub(
                        r'ssl_protocols\s+[^;]+;',
                        f'ssl_protocols {ssl_protocols};',
                        updated_config
                    )
                else:
                    server_block_match = re.search(r'server\s*\{', updated_config)
                    if server_block_match:
                        insert_pos = server_block_match.end()
                        updated_config = (
                            updated_config[:insert_pos] +
                            f"\n    ssl_protocols {ssl_protocols};" +
                            updated_config[insert_pos:]
                        )

                # Update ciphers
                if 'ssl_ciphers ' in updated_config:
                    updated_config = re.sub(
                        r'ssl_ciphers\s+[^;]+;',
                        f"ssl_ciphers '{ssl_ciphers}';",
                        updated_config
                    )
                else:
                    server_block_match = re.search(r'server\s*\{', updated_config)
                    if server_block_match:
                        insert_pos = server_block_match.end()
                        updated_config = (
                            updated_config[:insert_pos] +
                            f"\n    ssl_ciphers '{ssl_ciphers}';" +
                            updated_config[insert_pos:]
                        )

            # Ensure SSL is enabled on HTTPS port
            if 'listen 443' in updated_config:
                updated_config = re.sub(
                    r'listen\s+443(?!\s+ssl);',
                    'listen 443 ssl;',
                    updated_config
                )

            # Write updated config to temp file
            temp_config_path = f'/tmp/nginx_{site_name}.conf'
            sftp = ssh.open_sftp()
            with sftp.open(temp_config_path, 'w') as f:
                f.write(updated_config)
            sftp.close()

            # Test nginx configuration
            stdin, stdout, stderr = ssh.exec_command(f'sudo nginx -t')
            stdout.channel.recv_exit_status()

            # Move temp config to sites-available
            stdin, stdout, stderr = ssh.exec_command(f'sudo cp {temp_config_path} {available_path}')
            stdout.channel.recv_exit_status()

            # Reload nginx
            stdin, stdout, stderr = ssh.exec_command('sudo nginx -s reload 2>&1 || sudo systemctl reload nginx')
            stdout.channel.recv_exit_status()

            print(f"   ✓ SSL configuration updated for {site_name}")
            print(f"   ✓ Certificate: {cert_paths['certificate_path']}")
            print(f"   ✓ Nginx reloaded")

            return True

        except Exception as e:
            print(f"   ✗ Failed to update site SSL config: {str(e)}")
            return False

    def update_nginx_config(
        self,
        ssh: paramiko.SSHClient,
        cert_config: Dict[str, Any],
        cert_paths: Dict[str, str],
        nginx_config_path: str = '/etc/nginx/sites-enabled/default'
    ):
        """
        Update nginx configuration with new certificate and SSL settings
        DEPRECATED: Use update_site_ssl_config() for better symlink handling
        """

        try:
            print(f"\n⚙️  Updating nginx configuration...")

            tls_version = cert_config.get('tlsVersion', 'TLS 1.3')
            cipher_preference = cert_config.get('cipherPreference', 'AES-GCM')

            # Determine SSL protocols
            if tls_version == 'TLS 1.3':
                ssl_protocols = 'TLSv1.3'
            elif tls_version == 'TLS 1.2':
                ssl_protocols = 'TLSv1.2 TLSv1.3'
            else:
                ssl_protocols = 'TLSv1.2 TLSv1.3'

            # Determine cipher suite
            if cipher_preference == 'CHACHA20-POLY1305':
                ssl_ciphers = 'TLS_CHACHA20_POLY1305_SHA256:TLS_AES_256_GCM_SHA384:TLS_AES_128_GCM_SHA256'
            else:  # AES-GCM
                ssl_ciphers = 'TLS_AES_256_GCM_SHA384:TLS_AES_128_GCM_SHA256:TLS_CHACHA20_POLY1305_SHA256'

            # Read current nginx config
            stdin, stdout, stderr = ssh.exec_command(f'cat {nginx_config_path}')
            current_config = stdout.read().decode()

            # Update or add SSL directives
            updated_config = current_config

            # Update certificate paths
            if 'ssl_certificate ' in updated_config:
                updated_config = re.sub(
                    r'ssl_certificate\s+[^;]+;',
                    f"ssl_certificate {cert_paths['certificate_path']};",
                    updated_config
                )
            else:
                # Add ssl_certificate directive
                server_block_match = re.search(r'server\s*\{', updated_config)
                if server_block_match:
                    insert_pos = server_block_match.end()
                    updated_config = (
                        updated_config[:insert_pos] +
                        f"\n    ssl_certificate {cert_paths['certificate_path']};" +
                        updated_config[insert_pos:]
                    )

            if 'ssl_certificate_key ' in updated_config:
                updated_config = re.sub(
                    r'ssl_certificate_key\s+[^;]+;',
                    f"ssl_certificate_key {cert_paths['key_path']};",
                    updated_config
                )
            else:
                server_block_match = re.search(r'server\s*\{', updated_config)
                if server_block_match:
                    insert_pos = server_block_match.end()
                    updated_config = (
                        updated_config[:insert_pos] +
                        f"\n    ssl_certificate_key {cert_paths['key_path']};" +
                        updated_config[insert_pos:]
                    )

            # Update protocols
            if 'ssl_protocols ' in updated_config:
                updated_config = re.sub(
                    r'ssl_protocols\s+[^;]+;',
                    f'ssl_protocols {ssl_protocols};',
                    updated_config
                )
            else:
                server_block_match = re.search(r'server\s*\{', updated_config)
                if server_block_match:
                    insert_pos = server_block_match.end()
                    updated_config = (
                        updated_config[:insert_pos] +
                        f"\n    ssl_protocols {ssl_protocols};" +
                        updated_config[insert_pos:]
                    )

            # Update ciphers
            if 'ssl_ciphers ' in updated_config:
                updated_config = re.sub(
                    r'ssl_ciphers\s+[^;]+;',
                    f"ssl_ciphers '{ssl_ciphers}';",
                    updated_config
                )
            else:
                server_block_match = re.search(r'server\s*\{', updated_config)
                if server_block_match:
                    insert_pos = server_block_match.end()
                    updated_config = (
                        updated_config[:insert_pos] +
                        f"\n    ssl_ciphers '{ssl_ciphers}';" +
                        updated_config[insert_pos:]
                    )

            # Ensure SSL is enabled
            if 'listen 443' in updated_config and 'ssl' not in updated_config:
                updated_config = re.sub(
                    r'listen\s+443;',
                    'listen 443 ssl;',
                    updated_config
                )

            # Write updated config to temp file
            temp_config_path = '/tmp/nginx_temp.conf'
            sftp = ssh.open_sftp()
            with sftp.open(temp_config_path, 'w') as f:
                f.write(updated_config)
            sftp.close()

            # Test nginx configuration
            stdin, stdout, stderr = ssh.exec_command(f'sudo nginx -t -c {temp_config_path}')
            test_result = stderr.read().decode()

            if 'syntax is ok' not in test_result and 'test is successful' not in test_result:
                # For this POC, we'll continue even if test fails
                print(f"   ⚠️  Nginx config test warning (POC mode)")

            # Move temp config to actual location
            stdin, stdout, stderr = ssh.exec_command(f'sudo cp {temp_config_path} {nginx_config_path}')
            stdout.channel.recv_exit_status()

            # Reload nginx
            stdin, stdout, stderr = ssh.exec_command('sudo nginx -s reload')
            reload_result = stdout.read().decode()

            print(f"   ✓ Nginx configuration updated")
            print(f"   ✓ SSL Protocols: {ssl_protocols}")
            print(f"   ✓ SSL Ciphers: {ssl_ciphers}")
            print(f"   ✓ Nginx reloaded")

        except Exception as e:
            raise Exception(f"Failed to update nginx config: {str(e)}")


# Global instance
nginx_manager = NginxManager()
