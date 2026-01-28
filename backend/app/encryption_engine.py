"""
Dynamic Encryption Engine
Applies encryption/decryption based on field configurations
No hardcoded encryption logic - all driven by database lookups
"""

import base64
import json
import os
from typing import Any, Dict, Optional, Union
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.asymmetric import rsa, ec, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.backends import default_backend
from app.models import field_store, EncryptionType, EncryptionMethod


class KeyManager:
    """Manages encryption keys for different applications and fields"""

    def __init__(self):
        self.keys = {}  # In-memory key storage (POC)
        # Production: Use AWS KMS, HashiCorp Vault, or similar

    def get_or_create_key(self, app_id: str, field_id: str, method: str) -> bytes:
        """Get or create encryption key for a field"""
        key_id = f"{app_id}:{field_id}:{method}"

        if key_id not in self.keys:
            self.keys[key_id] = self._generate_key(method)

        return self.keys[key_id]

    def _generate_key(self, method: str) -> bytes:
        """Generate encryption key based on method"""
        if method in ['aes_256_gcm', 'aes_256_cbc', 'chacha20_poly1305']:
            return os.urandom(32)  # 256-bit key
        elif method in ['rsa_2048', 'rsa_4096']:
            key_size = 2048 if method == 'rsa_2048' else 4096
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=key_size,
                backend=default_backend()
            )
            return private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )
        elif method in ['ecdsa_p256', 'ecdsa_p384']:
            curve = ec.SECP256R1() if method == 'ecdsa_p256' else ec.SECP384R1()
            private_key = ec.generate_private_key(curve, default_backend())
            return private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )
        else:
            return os.urandom(32)  # Default

    def get_public_key(self, private_key_pem: bytes) -> bytes:
        """Extract public key from private key"""
        try:
            private_key = serialization.load_pem_private_key(
                private_key_pem,
                password=None,
                backend=default_backend()
            )
            public_key = private_key.public_key()
            return public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
        except Exception:
            return b''


class EncryptionEngine:
    """Dynamic encryption engine that applies encryption based on configuration"""

    def __init__(self):
        self.key_manager = KeyManager()

    def encrypt_field(self, app_id: str, field_name: str, value: Any) -> tuple[Any, Optional[Dict]]:
        """
        Encrypt a field value based on its configuration

        Args:
            app_id: Application ID
            field_name: Field name
            value: Value to encrypt

        Returns:
            (encrypted_value, metadata)
        """
        # Lookup encryption configuration
        config = field_store.get_encryption_config(app_id, field_name)

        if not config or config['encryption_type'] == EncryptionType.NONE.value:
            return value, None

        encryption_method = config['encryption_method']

        try:
            if encryption_method == EncryptionMethod.AES_256_GCM.value:
                return self._encrypt_aes_gcm(app_id, field_name, value)

            elif encryption_method == EncryptionMethod.AES_256_CBC.value:
                return self._encrypt_aes_cbc(app_id, field_name, value)

            elif encryption_method == EncryptionMethod.CHACHA20_POLY1305.value:
                return self._encrypt_chacha20(app_id, field_name, value)

            elif encryption_method in [EncryptionMethod.RSA_2048.value, EncryptionMethod.RSA_4096.value]:
                return self._encrypt_rsa(app_id, field_name, value, encryption_method)

            elif encryption_method in [EncryptionMethod.ECDSA_P256.value, EncryptionMethod.ECDSA_P384.value]:
                # ECDSA is for signing, not encryption. Use ECIES or hybrid approach
                return self._encrypt_aes_gcm(app_id, field_name, value)  # Fallback

            else:
                return value, None

        except Exception as e:
            print(f"Encryption error for {field_name}: {e}")
            return value, {'error': str(e)}

    def decrypt_field(self, app_id: str, field_name: str, encrypted_value: Any,
                     metadata: Optional[Dict] = None) -> Any:
        """
        Decrypt a field value based on its configuration

        Args:
            app_id: Application ID
            field_name: Field name
            encrypted_value: Encrypted value
            metadata: Encryption metadata (IV, nonce, etc.)

        Returns:
            Decrypted value
        """
        config = field_store.get_encryption_config(app_id, field_name)

        if not config or config['encryption_type'] == EncryptionType.NONE.value:
            return encrypted_value

        encryption_method = config['encryption_method']

        try:
            if encryption_method == EncryptionMethod.AES_256_GCM.value:
                return self._decrypt_aes_gcm(app_id, field_name, encrypted_value, metadata)

            elif encryption_method == EncryptionMethod.AES_256_CBC.value:
                return self._decrypt_aes_cbc(app_id, field_name, encrypted_value, metadata)

            elif encryption_method == EncryptionMethod.CHACHA20_POLY1305.value:
                return self._decrypt_chacha20(app_id, field_name, encrypted_value, metadata)

            elif encryption_method in [EncryptionMethod.RSA_2048.value, EncryptionMethod.RSA_4096.value]:
                return self._decrypt_rsa(app_id, field_name, encrypted_value, encryption_method)

            else:
                return encrypted_value

        except Exception as e:
            print(f"Decryption error for {field_name}: {e}")
            return encrypted_value

    def process_payload(self, app_id: str, payload: Dict, operation: str = 'encrypt') -> Dict:
        """
        Process entire payload (request/response) and apply encryption/decryption

        Args:
            app_id: Application ID
            payload: Request or response payload
            operation: 'encrypt' or 'decrypt'

        Returns:
            Processed payload with encryption metadata
        """
        processed = {}
        encryption_metadata = {}

        for field_name, value in payload.items():
            if isinstance(value, dict):
                # Recursively process nested objects
                processed[field_name] = self.process_payload(app_id, value, operation)
            elif isinstance(value, list):
                # Process arrays
                processed[field_name] = [
                    self.process_payload(app_id, item, operation) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                # Process individual field
                if operation == 'encrypt':
                    encrypted_value, metadata = self.encrypt_field(app_id, field_name, value)
                    processed[field_name] = encrypted_value
                    if metadata:
                        encryption_metadata[field_name] = metadata
                else:
                    metadata = encryption_metadata.get(field_name)
                    processed[field_name] = self.decrypt_field(app_id, field_name, value, metadata)

        if operation == 'encrypt' and encryption_metadata:
            processed['_encryption_metadata'] = encryption_metadata

        return processed

    # Encryption implementations

    def _encrypt_aes_gcm(self, app_id: str, field_id: str, value: Any) -> tuple[str, Dict]:
        """Encrypt using AES-256-GCM"""
        key = self.key_manager.get_or_create_key(app_id, field_id, 'aes_256_gcm')
        nonce = os.urandom(12)  # 96-bit nonce for GCM

        aesgcm = AESGCM(key)
        plaintext = str(value).encode('utf-8')
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)

        # Combine nonce + ciphertext and encode
        encrypted = base64.b64encode(nonce + ciphertext).decode('utf-8')

        return encrypted, {
            'method': 'aes_256_gcm',
            'nonce': base64.b64encode(nonce).decode('utf-8')
        }

    def _decrypt_aes_gcm(self, app_id: str, field_id: str, encrypted_value: str,
                         metadata: Optional[Dict]) -> str:
        """Decrypt using AES-256-GCM"""
        key = self.key_manager.get_or_create_key(app_id, field_id, 'aes_256_gcm')

        # Decode and extract nonce + ciphertext
        data = base64.b64decode(encrypted_value)
        nonce = data[:12]
        ciphertext = data[12:]

        aesgcm = AESGCM(key)
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)

        return plaintext.decode('utf-8')

    def _encrypt_aes_cbc(self, app_id: str, field_id: str, value: Any) -> tuple[str, Dict]:
        """Encrypt using AES-256-CBC"""
        key = self.key_manager.get_or_create_key(app_id, field_id, 'aes_256_cbc')
        iv = os.urandom(16)  # 128-bit IV

        # Pad plaintext to block size (16 bytes)
        plaintext = str(value).encode('utf-8')
        padding_length = 16 - (len(plaintext) % 16)
        padded_plaintext = plaintext + bytes([padding_length] * padding_length)

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_plaintext) + encryptor.finalize()

        encrypted = base64.b64encode(iv + ciphertext).decode('utf-8')

        return encrypted, {
            'method': 'aes_256_cbc',
            'iv': base64.b64encode(iv).decode('utf-8')
        }

    def _decrypt_aes_cbc(self, app_id: str, field_id: str, encrypted_value: str,
                         metadata: Optional[Dict]) -> str:
        """Decrypt using AES-256-CBC"""
        key = self.key_manager.get_or_create_key(app_id, field_id, 'aes_256_cbc')

        data = base64.b64decode(encrypted_value)
        iv = data[:16]
        ciphertext = data[16:]

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()

        # Remove padding
        padding_length = padded_plaintext[-1]
        plaintext = padded_plaintext[:-padding_length]

        return plaintext.decode('utf-8')

    def _encrypt_chacha20(self, app_id: str, field_id: str, value: Any) -> tuple[str, Dict]:
        """Encrypt using ChaCha20-Poly1305"""
        key = self.key_manager.get_or_create_key(app_id, field_id, 'chacha20_poly1305')
        nonce = os.urandom(12)  # 96-bit nonce

        chacha = ChaCha20Poly1305(key)
        plaintext = str(value).encode('utf-8')
        ciphertext = chacha.encrypt(nonce, plaintext, None)

        encrypted = base64.b64encode(nonce + ciphertext).decode('utf-8')

        return encrypted, {
            'method': 'chacha20_poly1305',
            'nonce': base64.b64encode(nonce).decode('utf-8')
        }

    def _decrypt_chacha20(self, app_id: str, field_id: str, encrypted_value: str,
                          metadata: Optional[Dict]) -> str:
        """Decrypt using ChaCha20-Poly1305"""
        key = self.key_manager.get_or_create_key(app_id, field_id, 'chacha20_poly1305')

        data = base64.b64decode(encrypted_value)
        nonce = data[:12]
        ciphertext = data[12:]

        chacha = ChaCha20Poly1305(key)
        plaintext = chacha.decrypt(nonce, ciphertext, None)

        return plaintext.decode('utf-8')

    def _encrypt_rsa(self, app_id: str, field_id: str, value: Any, method: str) -> tuple[str, Dict]:
        """Encrypt using RSA"""
        private_key_pem = self.key_manager.get_or_create_key(app_id, field_id, method)
        public_key_pem = self.key_manager.get_public_key(private_key_pem)

        public_key = serialization.load_pem_public_key(public_key_pem, backend=default_backend())

        plaintext = str(value).encode('utf-8')

        # RSA encryption with OAEP padding
        ciphertext = public_key.encrypt(
            plaintext,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )

        encrypted = base64.b64encode(ciphertext).decode('utf-8')

        return encrypted, {'method': method}

    def _decrypt_rsa(self, app_id: str, field_id: str, encrypted_value: str, method: str) -> str:
        """Decrypt using RSA"""
        private_key_pem = self.key_manager.get_or_create_key(app_id, field_id, method)
        private_key = serialization.load_pem_private_key(
            private_key_pem,
            password=None,
            backend=default_backend()
        )

        ciphertext = base64.b64decode(encrypted_value)

        plaintext = private_key.decrypt(
            ciphertext,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )

        return plaintext.decode('utf-8')


# Global encryption engine instance
encryption_engine = EncryptionEngine()


class EncryptionMiddleware:
    """
    Middleware to automatically encrypt/decrypt fields in requests/responses
    """

    def __init__(self, app_id: str):
        self.app_id = app_id
        self.engine = encryption_engine

    def process_request(self, request_data: Dict) -> Dict:
        """Process incoming request and encrypt fields as configured"""
        return self.engine.process_payload(self.app_id, request_data, operation='encrypt')

    def process_response(self, response_data: Dict) -> Dict:
        """Process outgoing response and encrypt fields as configured"""
        return self.engine.process_payload(self.app_id, response_data, operation='encrypt')

    def decrypt_request(self, request_data: Dict) -> Dict:
        """Decrypt incoming request fields"""
        return self.engine.process_payload(self.app_id, request_data, operation='decrypt')

    def decrypt_response(self, response_data: Dict) -> Dict:
        """Decrypt outgoing response fields"""
        return self.engine.process_payload(self.app_id, response_data, operation='decrypt')
