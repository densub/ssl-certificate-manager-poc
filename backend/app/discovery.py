"""
Field Discovery Module
Discovers fields from APIs, database schemas, and request/response payloads
"""

import re
import json
import requests
import inspect
from typing import Dict, List, Any, Optional
from urllib.parse import urljoin
from datetime import datetime
import hashlib


class APIDiscovery:
    """Discovers fields from API endpoints"""

    def __init__(self):
        self.discovered_fields = []

    @staticmethod
    def generate_field_id(app_id: str, field_name: str, source: str) -> str:
        """Generate unique field ID"""
        unique_str = f"{app_id}:{field_name}:{source}"
        return hashlib.md5(unique_str.encode()).hexdigest()

    def discover_from_openapi(self, app_id: str, openapi_spec: Dict) -> List[Dict]:
        """
        Discover fields from OpenAPI/Swagger specification

        Args:
            app_id: Application ID
            openapi_spec: OpenAPI specification dictionary

        Returns:
            List of discovered field configurations
        """
        fields = []

        # Parse paths and operations
        paths = openapi_spec.get('paths', {})

        for path, path_item in paths.items():
            for method, operation in path_item.items():
                if method.upper() not in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']:
                    continue

                # Discover request body fields
                request_body = operation.get('requestBody', {})
                if request_body:
                    request_fields = self._extract_fields_from_schema(
                        request_body.get('content', {}).get('application/json', {}).get('schema', {}),
                        prefix='request'
                    )

                    for field_name, field_info in request_fields.items():
                        field_id = self.generate_field_id(app_id, field_name, f"{method}:{path}")
                        fields.append({
                            'id': field_id,
                            'application_id': app_id,
                            'field_name': field_name,
                            'field_path': field_info['path'],
                            'field_type': 'input',
                            'data_type': field_info['type'],
                            'source': 'api_endpoint',
                            'endpoint': f"{method.upper()} {path}",
                            'is_required': field_info.get('required', False),
                            'metadata': {
                                'description': field_info.get('description', ''),
                                'format': field_info.get('format'),
                                'example': field_info.get('example')
                            }
                        })

                # Discover response fields
                responses = operation.get('responses', {})
                for status_code, response in responses.items():
                    if status_code.startswith('2'):  # Success responses
                        response_content = response.get('content', {}).get('application/json', {})
                        response_schema = response_content.get('schema', {})

                        response_fields = self._extract_fields_from_schema(
                            response_schema,
                            prefix='response'
                        )

                        for field_name, field_info in response_fields.items():
                            field_id = self.generate_field_id(app_id, field_name, f"{method}:{path}:response")
                            fields.append({
                                'id': field_id,
                                'application_id': app_id,
                                'field_name': field_name,
                                'field_path': field_info['path'],
                                'field_type': 'output',
                                'data_type': field_info['type'],
                                'source': 'api_endpoint',
                                'endpoint': f"{method.upper()} {path}",
                                'is_required': field_info.get('required', False),
                                'metadata': {
                                    'description': field_info.get('description', ''),
                                    'status_code': status_code
                                }
                            })

        return fields

    def discover_from_flask_app(self, app_id: str, flask_app) -> List[Dict]:
        """
        Discover fields from Flask application routes

        Args:
            app_id: Application ID
            flask_app: Flask application instance

        Returns:
            List of discovered field configurations
        """
        fields = []

        for rule in flask_app.url_map.iter_rules():
            if rule.endpoint == 'static':
                continue

            endpoint_func = flask_app.view_functions.get(rule.endpoint)
            if not endpoint_func:
                continue

            # Get function signature and docstring
            sig = inspect.signature(endpoint_func) if hasattr(inspect, 'signature') else None
            doc = inspect.getdoc(endpoint_func) or ""

            # Extract expected request/response fields from docstring or decorators
            # This is a simple implementation - can be enhanced with type hints

            for method in rule.methods:
                if method in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']:
                    fields.append({
                        'id': self.generate_field_id(app_id, rule.rule, f"{method}:discovery"),
                        'application_id': app_id,
                        'field_name': rule.endpoint,
                        'field_path': rule.rule,
                        'field_type': 'bidirectional',
                        'source': 'api_endpoint',
                        'endpoint': f"{method} {rule.rule}",
                        'metadata': {
                            'endpoint_function': rule.endpoint,
                            'description': doc[:200] if doc else ''
                        }
                    })

        return fields

    def discover_from_runtime_payload(self, app_id: str, endpoint: str, method: str,
                                     payload: Dict, direction: str = 'request') -> List[Dict]:
        """
        Discover fields from actual runtime request/response payloads

        Args:
            app_id: Application ID
            endpoint: API endpoint path
            method: HTTP method
            payload: Actual payload dictionary
            direction: 'request' or 'response'

        Returns:
            List of discovered field configurations
        """
        fields = []
        flat_fields = self._flatten_dict(payload)

        for field_path, value in flat_fields.items():
            field_name = field_path.split('.')[-1]  # Last part of path
            field_id = self.generate_field_id(app_id, field_path, f"{method}:{endpoint}:{direction}")

            # Detect sensitive fields
            is_sensitive, is_pii = self._detect_sensitive_field(field_name, value)

            fields.append({
                'id': field_id,
                'application_id': app_id,
                'field_name': field_name,
                'field_path': field_path,
                'field_type': 'input' if direction == 'request' else 'output',
                'data_type': type(value).__name__,
                'source': f'{direction}_payload',
                'endpoint': f"{method.upper()} {endpoint}",
                'is_sensitive': is_sensitive,
                'is_pii': is_pii,
                'metadata': {
                    'sample_value': self._sanitize_value(value, is_sensitive),
                    'discovered_at': datetime.utcnow().isoformat()
                }
            })

        return fields

    def _extract_fields_from_schema(self, schema: Dict, prefix: str = '',
                                   path: str = '', required_fields: List[str] = None) -> Dict:
        """Extract fields from JSON schema recursively"""
        fields = {}
        required_fields = required_fields or schema.get('required', [])

        if 'properties' in schema:
            for prop_name, prop_schema in schema['properties'].items():
                current_path = f"{path}.{prop_name}" if path else prop_name

                if prop_schema.get('type') == 'object':
                    # Recursively extract nested fields
                    nested_fields = self._extract_fields_from_schema(
                        prop_schema,
                        prefix=prefix,
                        path=current_path,
                        required_fields=prop_schema.get('required', [])
                    )
                    fields.update(nested_fields)
                elif prop_schema.get('type') == 'array':
                    # Handle arrays
                    items_schema = prop_schema.get('items', {})
                    if items_schema.get('type') == 'object':
                        nested_fields = self._extract_fields_from_schema(
                            items_schema,
                            prefix=prefix,
                            path=f"{current_path}[]",
                            required_fields=items_schema.get('required', [])
                        )
                        fields.update(nested_fields)
                    else:
                        fields[current_path] = {
                            'path': current_path,
                            'type': f"array<{items_schema.get('type', 'any')}>",
                            'required': prop_name in required_fields,
                            'description': prop_schema.get('description', ''),
                            'format': items_schema.get('format')
                        }
                else:
                    fields[current_path] = {
                        'path': current_path,
                        'type': prop_schema.get('type', 'string'),
                        'required': prop_name in required_fields,
                        'description': prop_schema.get('description', ''),
                        'format': prop_schema.get('format'),
                        'example': prop_schema.get('example')
                    }

        return fields

    def _flatten_dict(self, d: Dict, parent_key: str = '', sep: str = '.') -> Dict:
        """Flatten nested dictionary"""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Handle arrays - take first element as sample
                if v and isinstance(v[0], dict):
                    items.extend(self._flatten_dict(v[0], f"{new_key}[]", sep=sep).items())
                else:
                    items.append((new_key, v))
            else:
                items.append((new_key, v))
        return dict(items)

    def _detect_sensitive_field(self, field_name: str, value: Any) -> tuple[bool, bool]:
        """
        Detect if a field contains sensitive or PII data

        Returns:
            (is_sensitive, is_pii)
        """
        field_name_lower = field_name.lower()

        # PII patterns
        pii_patterns = [
            'email', 'phone', 'ssn', 'social_security',
            'passport', 'license', 'address', 'dob', 'birth',
            'name', 'firstname', 'lastname', 'username'
        ]

        # Sensitive data patterns
        sensitive_patterns = [
            'password', 'secret', 'key', 'token', 'auth',
            'credential', 'api_key', 'private', 'confidential',
            'card', 'cvv', 'pin', 'account'
        ]

        is_pii = any(pattern in field_name_lower for pattern in pii_patterns)
        is_sensitive = any(pattern in field_name_lower for pattern in sensitive_patterns)

        return is_sensitive or is_pii, is_pii

    def _sanitize_value(self, value: Any, is_sensitive: bool) -> str:
        """Sanitize value for sample storage"""
        if is_sensitive:
            return "***REDACTED***"

        if isinstance(value, (str, int, float, bool)):
            str_value = str(value)
            if len(str_value) > 100:
                return str_value[:100] + "..."
            return str_value

        return type(value).__name__


class DatabaseDiscovery:
    """Discovers fields from database schemas"""

    def __init__(self, connection_string: str = None):
        self.connection_string = connection_string

    def discover_from_postgresql(self, app_id: str, schema: str = 'public') -> List[Dict]:
        """
        Discover fields from PostgreSQL database schema

        Args:
            app_id: Application ID
            schema: Database schema name

        Returns:
            List of discovered field configurations
        """
        try:
            import psycopg2
            from psycopg2 import sql
        except ImportError:
            return []

        fields = []

        try:
            conn = psycopg2.connect(self.connection_string)
            cursor = conn.cursor()

            # Query to get all columns
            query = sql.SQL("""
                SELECT
                    table_name,
                    column_name,
                    data_type,
                    is_nullable,
                    column_default,
                    character_maximum_length
                FROM information_schema.columns
                WHERE table_schema = %s
                ORDER BY table_name, ordinal_position
            """)

            cursor.execute(query, (schema,))
            rows = cursor.fetchall()

            for row in rows:
                table_name, column_name, data_type, is_nullable, column_default, max_length = row

                field_id = APIDiscovery.generate_field_id(
                    app_id,
                    f"{table_name}.{column_name}",
                    "database"
                )

                # Detect sensitive fields
                is_sensitive, is_pii = APIDiscovery()._detect_sensitive_field(column_name, None)

                fields.append({
                    'id': field_id,
                    'application_id': app_id,
                    'field_name': column_name,
                    'field_path': f"{table_name}.{column_name}",
                    'field_type': 'bidirectional',
                    'data_type': data_type,
                    'source': 'database_schema',
                    'table_name': table_name,
                    'column_name': column_name,
                    'is_required': is_nullable == 'NO',
                    'is_sensitive': is_sensitive,
                    'is_pii': is_pii,
                    'metadata': {
                        'schema': schema,
                        'max_length': max_length,
                        'default_value': column_default
                    }
                })

            cursor.close()
            conn.close()

        except Exception as e:
            print(f"Error discovering PostgreSQL schema: {e}")

        return fields

    def discover_from_mongodb(self, app_id: str, database: str) -> List[Dict]:
        """
        Discover fields from MongoDB collections

        Args:
            app_id: Application ID
            database: Database name

        Returns:
            List of discovered field configurations
        """
        try:
            from pymongo import MongoClient
        except ImportError:
            return []

        fields = []

        try:
            client = MongoClient(self.connection_string)
            db = client[database]

            for collection_name in db.list_collection_names():
                collection = db[collection_name]

                # Sample documents to infer schema
                sample = collection.find_one()
                if sample:
                    flat_fields = APIDiscovery()._flatten_dict(sample)

                    for field_path, value in flat_fields.items():
                        if field_path == '_id':
                            continue

                        field_name = field_path.split('.')[-1]
                        field_id = APIDiscovery.generate_field_id(
                            app_id,
                            f"{collection_name}.{field_path}",
                            "mongodb"
                        )

                        is_sensitive, is_pii = APIDiscovery()._detect_sensitive_field(field_name, value)

                        fields.append({
                            'id': field_id,
                            'application_id': app_id,
                            'field_name': field_name,
                            'field_path': field_path,
                            'field_type': 'bidirectional',
                            'data_type': type(value).__name__,
                            'source': 'database_schema',
                            'table_name': collection_name,
                            'column_name': field_path,
                            'is_sensitive': is_sensitive,
                            'is_pii': is_pii,
                            'metadata': {
                                'database': database,
                                'sample_value': APIDiscovery()._sanitize_value(value, is_sensitive)
                            }
                        })

            client.close()

        except Exception as e:
            print(f"Error discovering MongoDB schema: {e}")

        return fields

    def discover_from_sqlalchemy_models(self, app_id: str, models: List) -> List[Dict]:
        """
        Discover fields from SQLAlchemy model definitions

        Args:
            app_id: Application ID
            models: List of SQLAlchemy model classes

        Returns:
            List of discovered field configurations
        """
        fields = []

        for model in models:
            table_name = model.__tablename__
            columns = model.__table__.columns

            for column in columns:
                field_id = APIDiscovery.generate_field_id(
                    app_id,
                    f"{table_name}.{column.name}",
                    "sqlalchemy"
                )

                is_sensitive, is_pii = APIDiscovery()._detect_sensitive_field(column.name, None)

                fields.append({
                    'id': field_id,
                    'application_id': app_id,
                    'field_name': column.name,
                    'field_path': f"{table_name}.{column.name}",
                    'field_type': 'bidirectional',
                    'data_type': str(column.type),
                    'source': 'database_schema',
                    'table_name': table_name,
                    'column_name': column.name,
                    'is_required': not column.nullable,
                    'is_sensitive': is_sensitive,
                    'is_pii': is_pii,
                    'metadata': {
                        'primary_key': column.primary_key,
                        'foreign_keys': [str(fk) for fk in column.foreign_keys],
                        'default': str(column.default) if column.default else None
                    }
                })

        return fields
