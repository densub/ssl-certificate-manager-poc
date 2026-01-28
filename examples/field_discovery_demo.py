"""
Field Discovery and Dynamic Encryption Demo
Demonstrates the complete workflow of discovering fields and configuring encryption
"""

import requests
import json
import time

# Configuration
API_BASE_URL = "http://localhost:5001/api"
APP_ID = "demo-app-001"


def print_section(title):
    """Print a formatted section header"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80 + "\n")


def print_json(data):
    """Pretty print JSON data"""
    print(json.dumps(data, indent=2))


def check_api_health():
    """Check if API is running"""
    print_section("1. Checking API Health")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        print(f"✓ API is running: {response.json()}")
        return True
    except Exception as e:
        print(f"✗ API is not accessible: {e}")
        print("Please start the backend server: cd backend && python run.py")
        return False


def discover_fields_from_payload():
    """Discover fields from a sample request payload"""
    print_section("2. Discovering Fields from Runtime Payload")

    sample_payload = {
        "user": {
            "email": "john.doe@example.com",
            "password": "SecureP@ss123",
            "profile": {
                "name": "John Doe",
                "ssn": "123-45-6789",
                "phone": "+1-555-0123",
                "address": {
                    "street": "123 Main St",
                    "city": "New York",
                    "zip": "10001"
                }
            }
        },
        "preferences": {
            "newsletter": True,
            "notifications": True
        },
        "payment": {
            "card_number": "4532-1234-5678-9012",
            "cvv": "123",
            "expiry": "12/25"
        }
    }

    print("Sample Payload:")
    print_json(sample_payload)

    discovery_request = {
        "application_id": APP_ID,
        "source": "runtime_payload",
        "config": {
            "endpoint": "/api/users/register",
            "method": "POST",
            "payload": sample_payload,
            "direction": "request"
        }
    }

    response = requests.post(
        f"{API_BASE_URL}/fields/discover",
        json=discovery_request
    )

    if response.status_code == 200:
        result = response.json()
        print(f"\n✓ Discovered {result['discovered_count']} fields")
        print("\nSample Discovered Fields:")
        for field in result['fields'][:5]:  # Show first 5
            print(f"  - {field['field_name']} ({field['field_path']})")
            if field.get('is_sensitive'):
                print(f"    [SENSITIVE] {field.get('is_pii') and '[PII]' or ''}")
        return result
    else:
        print(f"✗ Discovery failed: {response.text}")
        return None


def get_discovered_fields():
    """Get all discovered fields"""
    print_section("3. Viewing All Discovered Fields")

    response = requests.get(
        f"{API_BASE_URL}/fields/discovered",
        params={"application_id": APP_ID, "configured": "false"}
    )

    if response.status_code == 200:
        result = response.json()
        print(f"Total unconfigured fields: {result['count']}\n")

        # Categorize fields
        sensitive_fields = [f for f in result['fields'] if f.get('is_sensitive')]
        pii_fields = [f for f in result['fields'] if f.get('is_pii')]

        print(f"Sensitive fields detected: {len(sensitive_fields)}")
        for field in sensitive_fields:
            print(f"  - {field['field_name']} ({field['field_path']})")

        print(f"\nPII fields detected: {len(pii_fields)}")
        for field in pii_fields:
            print(f"  - {field['field_name']} ({field['field_path']})")

        return result['fields']
    else:
        print(f"✗ Failed to get discovered fields: {response.text}")
        return []


def configure_field_encryption(fields):
    """Configure encryption for discovered fields"""
    print_section("4. Configuring Encryption for Sensitive Fields")

    # Configuration rules based on sensitivity
    encryption_rules = {
        "password": {
            "encryption_type": "server_side",
            "encryption_method": "aes_256_gcm",
            "reason": "Password - highest security"
        },
        "ssn": {
            "encryption_type": "end_to_end",
            "encryption_method": "chacha20_poly1305",
            "reason": "PII - requires end-to-end protection"
        },
        "card_number": {
            "encryption_type": "end_to_end",
            "encryption_method": "aes_256_gcm",
            "reason": "Payment data - PCI compliance"
        },
        "cvv": {
            "encryption_type": "server_side",
            "encryption_method": "aes_256_gcm",
            "reason": "CVV - temporary encryption"
        },
        "email": {
            "encryption_type": "client_side",
            "encryption_method": "aes_256_gcm",
            "reason": "PII - searchable encryption"
        }
    }

    configurations = []

    for field in fields:
        field_name = field['field_name']

        # Check if field should be encrypted
        if field_name in encryption_rules:
            rule = encryption_rules[field_name]
            configurations.append({
                "field_name": field_name,
                "field_path": field.get('field_path', field_name),
                "field_type": field.get('field_type', 'bidirectional'),
                "encryption_type": rule["encryption_type"],
                "encryption_method": rule["encryption_method"],
                "is_sensitive": field.get('is_sensitive', True),
                "is_pii": field.get('is_pii', False),
                "source": field.get('source', 'manual')
            })

            print(f"\n✓ Configuring {field_name}:")
            print(f"  Type: {rule['encryption_type']}")
            print(f"  Method: {rule['encryption_method']}")
            print(f"  Reason: {rule['reason']}")

    # Bulk configure
    if configurations:
        response = requests.post(
            f"{API_BASE_URL}/fields/bulk-configure",
            json={
                "application_id": APP_ID,
                "configurations": configurations
            }
        )

        if response.status_code == 201:
            result = response.json()
            print(f"\n✓ Successfully configured {result['configured_count']} fields")
            return True
        else:
            print(f"\n✗ Configuration failed: {response.text}")
            return False


def test_encryption():
    """Test payload encryption"""
    print_section("5. Testing Payload Encryption")

    test_payload = {
        "email": "john.doe@example.com",
        "password": "SecureP@ss123",
        "ssn": "123-45-6789",
        "card_number": "4532-1234-5678-9012",
        "cvv": "123"
    }

    print("Original Payload:")
    print_json(test_payload)

    # Encrypt
    response = requests.post(
        f"{API_BASE_URL}/fields/encrypt",
        json={
            "application_id": APP_ID,
            "payload": test_payload
        }
    )

    if response.status_code == 200:
        result = response.json()
        encrypted_payload = result['encrypted_payload']

        print("\n✓ Encrypted Payload:")
        # Show encrypted values (truncated for readability)
        for key, value in encrypted_payload.items():
            if key != '_encryption_metadata':
                display_value = value[:50] + "..." if len(str(value)) > 50 else value
                print(f"  {key}: {display_value}")

        # Test decryption
        print_section("6. Testing Payload Decryption")

        decrypt_response = requests.post(
            f"{API_BASE_URL}/fields/decrypt",
            json={
                "application_id": APP_ID,
                "encrypted_payload": encrypted_payload
            }
        )

        if decrypt_response.status_code == 200:
            decrypted = decrypt_response.json()['decrypted_payload']

            print("✓ Decrypted Payload:")
            print_json(decrypted)

            # Verify
            matches = all(
                decrypted.get(k) == v
                for k, v in test_payload.items()
                if k != '_encryption_metadata'
            )

            if matches:
                print("\n✓ Encryption/Decryption successful - data integrity verified!")
            else:
                print("\n✗ Warning: Decrypted data doesn't match original")

            return True
        else:
            print(f"✗ Decryption failed: {decrypt_response.text}")
            return False
    else:
        print(f"✗ Encryption failed: {response.text}")
        return False


def view_configured_fields():
    """View all configured fields"""
    print_section("7. Viewing Configured Fields")

    response = requests.get(
        f"{API_BASE_URL}/fields/config/application/{APP_ID}"
    )

    if response.status_code == 200:
        result = response.json()
        print(f"Total configured fields: {result['count']}\n")

        # Group by encryption method
        by_method = {}
        for field in result['fields']:
            method = field.get('encryption_method', 'none')
            if method not in by_method:
                by_method[method] = []
            by_method[method].append(field)

        print("Configuration Summary:")
        for method, fields in by_method.items():
            print(f"\n  {method.upper()}:")
            for field in fields:
                print(f"    - {field['field_name']} ({field['encryption_type']})")

        return result['fields']
    else:
        print(f"✗ Failed to get configured fields: {response.text}")
        return []


def get_encryption_methods():
    """Get available encryption methods"""
    print_section("8. Available Encryption Methods")

    response = requests.get(f"{API_BASE_URL}/fields/methods")

    if response.status_code == 200:
        result = response.json()

        print("Encryption Types:")
        for enc_type in result['encryption_types']:
            print(f"  - {enc_type}")

        print("\nEncryption Methods:")
        for method in result['encryption_methods']:
            print(f"  - {method}")

        print("\nField Types:")
        for field_type in result['field_types']:
            print(f"  - {field_type}")

        return result
    else:
        print(f"✗ Failed to get encryption methods: {response.text}")
        return None


def main():
    """Run the complete demo"""
    print("\n" + "=" * 80)
    print("  FIELD DISCOVERY AND DYNAMIC ENCRYPTION DEMO")
    print("=" * 80)

    # 1. Health check
    if not check_api_health():
        return

    # 2. Discover fields
    discovery_result = discover_fields_from_payload()
    if not discovery_result:
        return

    time.sleep(1)

    # 3. View discovered fields
    fields = get_discovered_fields()
    if not fields:
        return

    time.sleep(1)

    # 4. Configure encryption
    if not configure_field_encryption(fields):
        return

    time.sleep(1)

    # 5-6. Test encryption/decryption
    if not test_encryption():
        return

    time.sleep(1)

    # 7. View configured fields
    view_configured_fields()

    time.sleep(1)

    # 8. Show available methods
    get_encryption_methods()

    print_section("Demo Complete!")
    print("✓ Successfully demonstrated:")
    print("  1. Field discovery from runtime payloads")
    print("  2. Automatic sensitive field detection")
    print("  3. Bulk field encryption configuration")
    print("  4. Dynamic payload encryption")
    print("  5. Dynamic payload decryption")
    print("  6. Configuration management")
    print("\nNext Steps:")
    print("  - View dashboard UI at: http://localhost:5173")
    print("  - Try discovering from database schemas")
    print("  - Test with your own application payloads")
    print("  - Enable encryption interceptor in frontend")
    print("\n" + "=" * 80 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\n✗ Error during demo: {e}")
        import traceback
        traceback.print_exc()
