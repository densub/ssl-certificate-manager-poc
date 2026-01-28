"""
Advanced Application Discovery - Intelligent field detection for Express/Node.js applications
Analyzes application code to automatically discover input and output fields
"""

import re
import json
import hashlib
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import paramiko
from pathlib import Path


class AdvancedDiscoveryEngine:
    """
    Intelligent discovery engine that scans application code to find:
    - Input fields from HTML forms, React components, and API endpoints
    - Output fields from database operations, API responses, and file writes
    - Data flow patterns and encryption opportunities
    """

    def __init__(self, ssh_client: paramiko.SSHClient, app_path: str):
        self.ssh = ssh_client
        self.app_path = app_path
        self.discovered_fields = {
            'inputFields': [],
            'outputFields': [],
            'apiEndpoints': [],
            'databaseSchemas': []
        }

    def discover_all(self) -> Dict[str, Any]:
        """Run all discovery methods and return comprehensive results"""

        print(f"Starting comprehensive discovery for {self.app_path}...")

        # 1. Scan file structure
        file_structure = self._scan_file_structure()

        # 2. Discover Express routes and API endpoints
        self._discover_express_routes(file_structure)

        # 3. Discover HTML/JSX form inputs
        self._discover_html_inputs(file_structure)

        # 4. Discover React/Vue component inputs
        self._discover_component_inputs(file_structure)

        # 5. Discover database operations and schemas
        self._discover_database_operations(file_structure)

        # 6. Discover API calls and fetch requests
        self._discover_api_calls(file_structure)

        # 7. Analyze data flow and identify sensitive fields
        self._analyze_data_flow()

        # 8. Generate encryption recommendations
        self._generate_recommendations()

        return self.discovered_fields

    def _scan_file_structure(self) -> Dict[str, List[str]]:
        """Scan the application directory and categorize files"""

        print("Scanning application file structure...")

        file_structure = {
            'javascript': [],
            'typescript': [],
            'html': [],
            'jsx': [],
            'tsx': [],
            'json': [],
            'config': []
        }

        try:
            # Find all relevant files in the application directory
            find_command = f"""
            find {self.app_path} -type f \\( \
                -name "*.js" -o \
                -name "*.ts" -o \
                -name "*.jsx" -o \
                -name "*.tsx" -o \
                -name "*.html" -o \
                -name "*.json" -o \
                -name "*.config.js" \
            \\) ! -path "*/node_modules/*" ! -path "*/.git/*" ! -path "*/dist/*" ! -path "*/build/*"
            """

            stdin, stdout, stderr = self.ssh.exec_command(find_command)
            files = stdout.read().decode().strip().split('\n')

            for file_path in files:
                if not file_path:
                    continue

                file_path = file_path.strip()

                if file_path.endswith('.js'):
                    if 'config' in file_path:
                        file_structure['config'].append(file_path)
                    else:
                        file_structure['javascript'].append(file_path)
                elif file_path.endswith('.ts'):
                    file_structure['typescript'].append(file_path)
                elif file_path.endswith('.jsx'):
                    file_structure['jsx'].append(file_path)
                elif file_path.endswith('.tsx'):
                    file_structure['tsx'].append(file_path)
                elif file_path.endswith('.html'):
                    file_structure['html'].append(file_path)
                elif file_path.endswith('.json'):
                    file_structure['json'].append(file_path)

            print(f"Found {sum(len(v) for v in file_structure.values())} files")

        except Exception as e:
            print(f"Error scanning file structure: {str(e)}")

        return file_structure

    def _discover_express_routes(self, file_structure: Dict[str, List[str]]):
        """Discover Express.js routes and extract request body fields"""

        print("Discovering Express routes...")

        # Patterns to match Express route definitions
        route_patterns = [
            r"(?:app|router)\.(get|post|put|patch|delete)\s*\(\s*['\"]([^'\"]+)['\"]",
            r"router\.route\(['\"]([^'\"]+)['\"]\)",
        ]

        # Patterns to match request body access
        body_patterns = [
            r"req\.body\.(\w+)",
            r"req\.body\[['\"](\w+)['\"]\]"
            r"const\s*\{([^}]+)\}\s*=\s*req\.body",
            r"destructuring.*req\.body"
        ]

        # Patterns to match response data
        response_patterns = [
            r"res\.json\s*\(\s*\{([^}]+)\}",
            r"res\.send\s*\(\s*\{([^}]+)\}",
        ]

        all_js_files = (
            file_structure['javascript'] +
            file_structure['typescript'] +
            file_structure['jsx'] +
            file_structure['tsx']
        )

        for file_path in all_js_files[:50]:  # Limit to first 50 files for performance
            try:
                # Read file content
                stdin, stdout, stderr = self.ssh.exec_command(f'cat "{file_path}"')
                content = stdout.read().decode()

                # Find routes
                routes_found = []
                for pattern in route_patterns:
                    matches = re.finditer(pattern, content)
                    for match in matches:
                        if len(match.groups()) >= 2:
                            method = match.group(1).upper()
                            path = match.group(2)
                        else:
                            method = 'GET'
                            path = match.group(1)

                        routes_found.append({
                            'method': method,
                            'path': path,
                            'file': file_path
                        })

                # For POST/PUT/PATCH routes, extract body fields
                for route in routes_found:
                    if route['method'] in ['POST', 'PUT', 'PATCH']:
                        # Find the route handler in content
                        route_match = re.search(
                            rf"{route['method'].lower()}\s*\(\s*['\"]" +
                            re.escape(route['path']) +
                            r"['\"].*?\{(.*?)\}\s*\)",
                            content,
                            re.DOTALL
                        )

                        if route_match:
                            handler_content = route_match.group(1)

                            # Extract body fields
                            for pattern in body_patterns:
                                matches = re.finditer(pattern, handler_content)
                                for match in matches:
                                    field_name = match.group(1).strip()

                                    # Handle destructuring
                                    if ',' in field_name:
                                        fields = [f.strip() for f in field_name.split(',')]
                                    else:
                                        fields = [field_name]

                                    for field in fields:
                                        if field and not field.startswith('_'):
                                            self._add_input_field(
                                                field_name=field,
                                                field_type='api_body',
                                                source=file_path,
                                                endpoint=f"{route['method']} {route['path']}",
                                                data_type=self._infer_data_type(field, content)
                                            )

                # Extract response fields
                for pattern in response_patterns:
                    matches = re.finditer(pattern, content)
                    for match in matches:
                        response_body = match.group(1)
                        # Parse response fields
                        field_matches = re.finditer(r'(\w+)\s*:', response_body)
                        for field_match in field_matches:
                            field_name = field_match.group(1)
                            self._add_output_field(
                                field_name=field_name,
                                field_type='api_response',
                                source=file_path,
                                destination='API Response',
                                data_type=self._infer_data_type(field_name, content)
                            )

            except Exception as e:
                print(f"Error processing {file_path}: {str(e)}")
                continue

    def _discover_html_inputs(self, file_structure: Dict[str, List[str]]):
        """Discover HTML form inputs and data attributes"""

        print("Discovering HTML form inputs...")

        # Patterns for HTML inputs
        input_patterns = [
            r'<input[^>]*name\s*=\s*["\']([^"\']+)["\'][^>]*>',
            r'<input[^>]*id\s*=\s*["\']([^"\']+)["\'][^>]*>',
            r'<textarea[^>]*name\s*=\s*["\']([^"\']+)["\'][^>]*>',
            r'<select[^>]*name\s*=\s*["\']([^"\']+)["\'][^>]*>',
        ]

        type_pattern = r'type\s*=\s*["\']([^"\']+)["\']'

        for file_path in file_structure['html']:
            try:
                stdin, stdout, stderr = self.ssh.exec_command(f'cat "{file_path}"')
                content = stdout.read().decode()

                for pattern in input_patterns:
                    matches = re.finditer(pattern, content)
                    for match in matches:
                        field_name = match.group(1)

                        # Try to find the input type
                        input_tag = match.group(0)
                        type_match = re.search(type_pattern, input_tag)
                        input_type = type_match.group(1) if type_match else 'text'

                        self._add_input_field(
                            field_name=field_name,
                            field_type='html_input',
                            source=file_path,
                            endpoint=file_path.split('/')[-1],
                            data_type=input_type
                        )

            except Exception as e:
                print(f"Error processing HTML file {file_path}: {str(e)}")
                continue

    def _discover_component_inputs(self, file_structure: Dict[str, List[str]]):
        """Discover React/Vue component inputs and state variables"""

        print("Discovering component inputs...")

        # React patterns
        react_patterns = [
            r'<input[^>]*name\s*=\s*["\']([^"\']+)["\']',
            r'<Input[^>]*name\s*=\s*["\']([^"\']+)["\']',
            r'<TextField[^>]*name\s*=\s*["\']([^"\']+)["\']',
            r'useState\s*\(\s*["\']([^"\']+)["\']',
            r'const\s+\[(\w+),\s*set\w+\]\s*=\s*useState',
        ]

        component_files = file_structure['jsx'] + file_structure['tsx']

        for file_path in component_files[:30]:  # Limit for performance
            try:
                stdin, stdout, stderr = self.ssh.exec_command(f'cat "{file_path}"')
                content = stdout.read().decode()

                for pattern in react_patterns:
                    matches = re.finditer(pattern, content)
                    for match in matches:
                        field_name = match.group(1)

                        self._add_input_field(
                            field_name=field_name,
                            field_type='component_input',
                            source=file_path,
                            endpoint=file_path.split('/')[-1],
                            data_type=self._infer_data_type(field_name, content)
                        )

            except Exception as e:
                print(f"Error processing component file {file_path}: {str(e)}")
                continue

    def _discover_database_operations(self, file_structure: Dict[str, List[str]]):
        """Discover database operations and extract field names"""

        print("Discovering database operations...")

        # MongoDB patterns
        mongo_patterns = [
            r'db\.collection\(["\'](\w+)["\']\)',
            r'\.insertOne\s*\(\s*\{([^}]+)\}',
            r'\.insertMany\s*\(\s*\[',
            r'\.updateOne\s*\([^,]+,\s*\{\s*\$set\s*:\s*\{([^}]+)\}',
            r'\.find\s*\(\s*\{([^}]+)\}',
        ]

        # SQL patterns
        sql_patterns = [
            r'INSERT\s+INTO\s+(\w+)\s*\(([^)]+)\)',
            r'UPDATE\s+(\w+)\s+SET\s+([^W]+)WHERE',
            r'SELECT\s+([^F]+)FROM\s+(\w+)',
        ]

        # Sequelize/ORM patterns
        orm_patterns = [
            r'\.create\s*\(\s*\{([^}]+)\}',
            r'\.update\s*\(\s*\{([^}]+)\}',
            r'Model\.define\s*\([^,]+,\s*\{([^}]+)\}',
        ]

        all_files = file_structure['javascript'] + file_structure['typescript']

        for file_path in all_files[:50]:
            try:
                stdin, stdout, stderr = self.ssh.exec_command(f'cat "{file_path}"')
                content = stdout.read().decode()

                # Check for MongoDB operations
                for pattern in mongo_patterns:
                    matches = re.finditer(pattern, content, re.IGNORECASE)
                    for match in matches:
                        if len(match.groups()) >= 1:
                            data = match.group(1)
                            # Extract field names from object
                            field_matches = re.finditer(r'(\w+)\s*:', data)
                            for field_match in field_matches:
                                field_name = field_match.group(1)
                                self._add_output_field(
                                    field_name=field_name,
                                    field_type='database_write',
                                    source=file_path,
                                    destination='MongoDB',
                                    data_type=self._infer_data_type(field_name, content)
                                )

                # Check for SQL operations
                for pattern in sql_patterns:
                    matches = re.finditer(pattern, content, re.IGNORECASE)
                    for match in matches:
                        if 'INSERT' in match.group(0).upper():
                            table = match.group(1)
                            fields = match.group(2).split(',')
                            for field in fields:
                                field_name = field.strip()
                                self._add_output_field(
                                    field_name=field_name,
                                    field_type='database_write',
                                    source=file_path,
                                    destination=f'SQL Table: {table}',
                                    data_type='unknown'
                                )

                # Check for ORM operations
                for pattern in orm_patterns:
                    matches = re.finditer(pattern, content)
                    for match in matches:
                        data = match.group(1)
                        field_matches = re.finditer(r'(\w+)\s*:', data)
                        for field_match in field_matches:
                            field_name = field_match.group(1)
                            if field_name not in ['type', 'allowNull', 'defaultValue']:
                                self._add_output_field(
                                    field_name=field_name,
                                    field_type='database_write',
                                    source=file_path,
                                    destination='Database (ORM)',
                                    data_type=self._infer_data_type(field_name, content)
                                )

            except Exception as e:
                print(f"Error processing database operations in {file_path}: {str(e)}")
                continue

    def _discover_api_calls(self, file_structure: Dict[str, List[str]]):
        """Discover API calls using fetch, axios, etc."""

        print("Discovering API calls...")

        api_patterns = [
            r'fetch\s*\(\s*["\']([^"\']+)["\']',
            r'axios\.(get|post|put|delete|patch)\s*\(\s*["\']([^"\']+)["\']',
            r'\.then\s*\(\s*(?:response|res)\s*=>\s*\{([^}]+)\}',
        ]

        all_files = (
            file_structure['javascript'] +
            file_structure['typescript'] +
            file_structure['jsx'] +
            file_structure['tsx']
        )

        for file_path in all_files[:40]:
            try:
                stdin, stdout, stderr = self.ssh.exec_command(f'cat "{file_path}"')
                content = stdout.read().decode()

                # Find API endpoints being called
                for pattern in api_patterns:
                    matches = re.finditer(pattern, content)
                    for match in matches:
                        if 'fetch' in pattern or 'axios' in pattern:
                            endpoint = match.group(1) if 'fetch' in pattern else match.group(2)

                            self.discovered_fields['apiEndpoints'].append({
                                'endpoint': endpoint,
                                'source': file_path,
                                'timestamp': datetime.utcnow().isoformat()
                            })

            except Exception as e:
                print(f"Error discovering API calls in {file_path}: {str(e)}")
                continue

    def _analyze_data_flow(self):
        """Analyze discovered fields to identify data flow and sensitive information"""

        print("Analyzing data flow...")

        # Sensitive field keywords
        sensitive_keywords = {
            'password', 'pwd', 'pass', 'secret', 'token', 'auth', 'key',
            'ssn', 'social', 'credit', 'card', 'cvv', 'pin', 'account',
            'email', 'phone', 'address', 'dob', 'birthdate', 'passport',
            'license', 'medical', 'health', 'salary', 'income'
        }

        pii_keywords = {
            'email', 'phone', 'address', 'name', 'firstname', 'lastname',
            'dob', 'birthdate', 'ssn', 'passport', 'license'
        }

        # Mark sensitive input fields
        for field in self.discovered_fields['inputFields']:
            field_name_lower = field['fieldName'].lower()

            field['isSensitive'] = any(keyword in field_name_lower for keyword in sensitive_keywords)
            field['isPII'] = any(keyword in field_name_lower for keyword in pii_keywords)

            # Recommend encryption for sensitive fields
            if field['isSensitive'] or field['isPII']:
                field['encryptionRecommended'] = True
                field['recommendedEncryption'] = 'client_side'
                field['recommendedMethod'] = 'aes_256_gcm'

        # Mark sensitive output fields
        for field in self.discovered_fields['outputFields']:
            field_name_lower = field['fieldName'].lower()

            field['isSensitive'] = any(keyword in field_name_lower for keyword in sensitive_keywords)
            field['isPII'] = any(keyword in field_name_lower for keyword in pii_keywords)

            if field['isSensitive'] or field['isPII']:
                field['encryptionRecommended'] = True
                field['recommendedEncryption'] = 'server_side'
                field['recommendedMethod'] = 'aes_256_gcm'

    def _generate_recommendations(self):
        """Generate encryption and security recommendations"""

        print("Generating recommendations...")

        total_input_fields = len(self.discovered_fields['inputFields'])
        total_output_fields = len(self.discovered_fields['outputFields'])

        sensitive_input_count = sum(
            1 for f in self.discovered_fields['inputFields']
            if f.get('isSensitive', False)
        )

        sensitive_output_count = sum(
            1 for f in self.discovered_fields['outputFields']
            if f.get('isSensitive', False)
        )

        self.discovered_fields['summary'] = {
            'totalInputFields': total_input_fields,
            'totalOutputFields': total_output_fields,
            'sensitiveInputFields': sensitive_input_count,
            'sensitiveOutputFields': sensitive_output_count,
            'encryptionCoverage': 0.0,
            'recommendations': []
        }

        # Generate recommendations
        if sensitive_input_count > 0:
            self.discovered_fields['summary']['recommendations'].append({
                'priority': 'high',
                'category': 'input_encryption',
                'message': f'Found {sensitive_input_count} sensitive input fields. Implement client-side encryption.'
            })

        if sensitive_output_count > 0:
            self.discovered_fields['summary']['recommendations'].append({
                'priority': 'high',
                'category': 'output_encryption',
                'message': f'Found {sensitive_output_count} sensitive output fields. Implement database encryption.'
            })

        if len(self.discovered_fields['apiEndpoints']) > 0:
            self.discovered_fields['summary']['recommendations'].append({
                'priority': 'medium',
                'category': 'transport_security',
                'message': f'Found {len(self.discovered_fields["apiEndpoints"])} API endpoints. Ensure TLS 1.3 is enabled.'
            })

    def _add_input_field(self, field_name: str, field_type: str, source: str,
                        endpoint: str, data_type: str):
        """Add discovered input field with deduplication"""

        # Create unique identifier
        field_id = hashlib.md5(
            f"{field_name}_{endpoint}_{field_type}".encode()
        ).hexdigest()[:12]

        # Check if already exists
        existing = next(
            (f for f in self.discovered_fields['inputFields'] if f.get('id') == field_id),
            None
        )

        if not existing:
            self.discovered_fields['inputFields'].append({
                'id': field_id,
                'fieldName': field_name,
                'fieldType': field_type,
                'dataType': data_type,
                'source': source,
                'endpoint': endpoint,
                'encrypted': False,
                'encryptionType': None,
                'timestamp': datetime.utcnow().isoformat()
            })

    def _add_output_field(self, field_name: str, field_type: str, source: str,
                         destination: str, data_type: str):
        """Add discovered output field with deduplication"""

        # Create unique identifier
        field_id = hashlib.md5(
            f"{field_name}_{destination}_{field_type}".encode()
        ).hexdigest()[:12]

        # Check if already exists
        existing = next(
            (f for f in self.discovered_fields['outputFields'] if f.get('id') == field_id),
            None
        )

        if not existing:
            self.discovered_fields['outputFields'].append({
                'id': field_id,
                'fieldName': field_name,
                'fieldType': field_type,
                'dataType': data_type,
                'source': source,
                'destination': destination,
                'encrypted': False,
                'encryptionType': None,
                'timestamp': datetime.utcnow().isoformat()
            })

    def _infer_data_type(self, field_name: str, content: str) -> str:
        """Infer data type from field name and surrounding context"""

        field_lower = field_name.lower()

        # Common type mappings
        type_mappings = {
            'email': 'email',
            'password': 'password',
            'phone': 'phone',
            'age': 'number',
            'date': 'date',
            'time': 'time',
            'url': 'url',
            'address': 'text',
            'name': 'text',
            'description': 'text',
            'id': 'string',
            'count': 'number',
            'amount': 'number',
            'price': 'number',
        }

        for keyword, data_type in type_mappings.items():
            if keyword in field_lower:
                return data_type

        # Try to find type definition in content
        type_pattern = rf'{field_name}\s*:\s*(\w+)'
        match = re.search(type_pattern, content)
        if match:
            return match.group(1).lower()

        return 'string'


def run_advanced_discovery(ssh_client: paramiko.SSHClient, app_path: str) -> Dict[str, Any]:
    """
    Main entry point for advanced discovery

    Args:
        ssh_client: Paramiko SSH client connected to remote server
        app_path: Path to the application directory on remote server

    Returns:
        Dictionary containing discovered fields and recommendations
    """

    engine = AdvancedDiscoveryEngine(ssh_client, app_path)
    return engine.discover_all()
