"""
Database models for QuantumGuard SSL Certificate Manager
Supports field discovery and dynamic encryption configuration
"""

from datetime import datetime
from enum import Enum
import json


class EncryptionType(Enum):
    """Encryption type enum"""
    CLIENT_SIDE = "client_side"
    SERVER_SIDE = "server_side"
    END_TO_END = "end_to_end"
    NONE = "none"


class EncryptionMethod(Enum):
    """Encryption method enum"""
    AES_256_GCM = "aes_256_gcm"
    AES_256_CBC = "aes_256_cbc"
    CHACHA20_POLY1305 = "chacha20_poly1305"
    RSA_2048 = "rsa_2048"
    RSA_4096 = "rsa_4096"
    ECDSA_P256 = "ecdsa_p256"
    ECDSA_P384 = "ecdsa_p384"
    KYBER_768 = "kyber_768"  # Post-quantum
    DILITHIUM_3 = "dilithium_3"  # Post-quantum
    NONE = "none"


class FieldType(Enum):
    """Field type enum"""
    INPUT = "input"
    OUTPUT = "output"
    BIDIRECTIONAL = "bidirectional"


class FieldSource(Enum):
    """Source of field discovery"""
    API_ENDPOINT = "api_endpoint"
    DATABASE_SCHEMA = "database_schema"
    REQUEST_PAYLOAD = "request_payload"
    RESPONSE_PAYLOAD = "response_payload"
    MANUAL = "manual"


# In-memory storage (for POC)
# Production: Replace with SQLAlchemy ORM models
class FieldConfigurationStore:
    """In-memory store for field configurations with production migration path"""

    def __init__(self):
        self.field_configs = {}  # key: field_id, value: config dict
        self.discovered_fields = {}  # key: field_id, value: discovery dict
        self.application_fields = {}  # key: app_id, value: list of field_ids

    def add_field_config(self, field_id, config):
        """Add or update field configuration"""
        config['updated_at'] = datetime.utcnow().isoformat()
        if field_id not in self.field_configs:
            config['created_at'] = config['updated_at']
        self.field_configs[field_id] = config

        # Link to application
        app_id = config.get('application_id')
        if app_id:
            if app_id not in self.application_fields:
                self.application_fields[app_id] = []
            if field_id not in self.application_fields[app_id]:
                self.application_fields[app_id].append(field_id)

        return field_id

    def get_field_config(self, field_id):
        """Get field configuration by ID"""
        return self.field_configs.get(field_id)

    def get_fields_by_application(self, app_id):
        """Get all field configurations for an application"""
        field_ids = self.application_fields.get(app_id, [])
        return {fid: self.field_configs[fid] for fid in field_ids if fid in self.field_configs}

    def add_discovered_field(self, field_id, discovery_data):
        """Add discovered field information"""
        discovery_data['discovered_at'] = datetime.utcnow().isoformat()
        self.discovered_fields[field_id] = discovery_data
        return field_id

    def get_discovered_fields(self, app_id=None, source=None):
        """Get discovered fields, optionally filtered by app or source"""
        fields = self.discovered_fields

        if app_id:
            fields = {k: v for k, v in fields.items() if v.get('application_id') == app_id}

        if source:
            fields = {k: v for k, v in fields.items() if v.get('source') == source}

        return fields

    def update_field_encryption(self, field_id, encryption_type, encryption_method, key_info=None):
        """Update encryption settings for a field"""
        if field_id not in self.field_configs:
            return None

        self.field_configs[field_id].update({
            'encryption_type': encryption_type,
            'encryption_method': encryption_method,
            'key_info': key_info,
            'updated_at': datetime.utcnow().isoformat()
        })

        return self.field_configs[field_id]

    def delete_field_config(self, field_id):
        """Delete field configuration"""
        if field_id in self.field_configs:
            config = self.field_configs[field_id]
            app_id = config.get('application_id')

            # Remove from app mapping
            if app_id and app_id in self.application_fields:
                if field_id in self.application_fields[app_id]:
                    self.application_fields[app_id].remove(field_id)

            del self.field_configs[field_id]

        if field_id in self.discovered_fields:
            del self.discovered_fields[field_id]

        return True

    def get_encryption_config(self, application_id, field_name):
        """
        Get encryption configuration for a specific field in an application
        Used by the encryption engine for lookups
        """
        fields = self.get_fields_by_application(application_id)
        for field_id, config in fields.items():
            if config.get('field_name') == field_name:
                return {
                    'encryption_type': config.get('encryption_type', EncryptionType.NONE.value),
                    'encryption_method': config.get('encryption_method', EncryptionMethod.NONE.value),
                    'key_info': config.get('key_info', {}),
                    'field_type': config.get('field_type', FieldType.BIDIRECTIONAL.value)
                }
        return None


# Global store instance
field_store = FieldConfigurationStore()


# SQLAlchemy models for production use
# Uncomment and use these when migrating to PostgreSQL

"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class FieldConfiguration(db.Model):
    '''Field configuration model for production database'''
    __tablename__ = 'field_configurations'

    id = db.Column(db.String(100), primary_key=True)
    application_id = db.Column(db.String(100), nullable=False, index=True)
    field_name = db.Column(db.String(200), nullable=False)
    field_path = db.Column(db.String(500))  # JSON path or dot notation
    field_type = db.Column(db.Enum(FieldType), nullable=False)
    data_type = db.Column(db.String(50))  # string, number, object, array, etc.

    encryption_type = db.Column(db.Enum(EncryptionType), default=EncryptionType.NONE)
    encryption_method = db.Column(db.Enum(EncryptionMethod), default=EncryptionMethod.NONE)
    key_info = db.Column(db.JSON)  # Stores key references, not actual keys

    source = db.Column(db.Enum(FieldSource), nullable=False)
    endpoint = db.Column(db.String(500))  # API endpoint if applicable
    table_name = db.Column(db.String(200))  # DB table if applicable
    column_name = db.Column(db.String(200))  # DB column if applicable

    is_sensitive = db.Column(db.Boolean, default=False)
    is_pii = db.Column(db.Boolean, default=False)
    is_required = db.Column(db.Boolean, default=False)

    metadata_json = db.Column(db.JSON)  # Additional metadata

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        db.Index('idx_app_field', 'application_id', 'field_name'),
        db.UniqueConstraint('application_id', 'field_path', name='uq_app_field_path')
    )

    def to_dict(self):
        return {
            'id': self.id,
            'application_id': self.application_id,
            'field_name': self.field_name,
            'field_path': self.field_path,
            'field_type': self.field_type.value,
            'data_type': self.data_type,
            'encryption_type': self.encryption_type.value,
            'encryption_method': self.encryption_method.value,
            'key_info': self.key_info,
            'source': self.source.value,
            'endpoint': self.endpoint,
            'table_name': self.table_name,
            'column_name': self.column_name,
            'is_sensitive': self.is_sensitive,
            'is_pii': self.is_pii,
            'is_required': self.is_required,
            'metadata': self.metadata_json,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class DiscoveredField(db.Model):
    '''Discovered field tracking'''
    __tablename__ = 'discovered_fields'

    id = db.Column(db.String(100), primary_key=True)
    application_id = db.Column(db.String(100), nullable=False, index=True)
    field_name = db.Column(db.String(200), nullable=False)
    field_path = db.Column(db.String(500))
    source = db.Column(db.Enum(FieldSource), nullable=False)

    discovery_metadata = db.Column(db.JSON)  # Full discovery context
    sample_value = db.Column(db.Text)  # Sanitized sample

    is_configured = db.Column(db.Boolean, default=False)
    configuration_id = db.Column(db.String(100), db.ForeignKey('field_configurations.id'))

    discovered_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'application_id': self.application_id,
            'field_name': self.field_name,
            'field_path': self.field_path,
            'source': self.source.value,
            'discovery_metadata': self.discovery_metadata,
            'sample_value': self.sample_value,
            'is_configured': self.is_configured,
            'configuration_id': self.configuration_id,
            'discovered_at': self.discovered_at.isoformat(),
            'last_seen_at': self.last_seen_at.isoformat()
        }
"""
