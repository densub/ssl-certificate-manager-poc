"""
Test script to demonstrate QuantumGuard integration

This script simulates an application registering fields with QuantumGuard
and handling configuration changes.

Run with: python test-integration.py
"""

import requests
import json
from datetime import datetime

# Configuration
DASHBOARD_URL = 'http://localhost:5001'
API_KEY = 'test-api-key-12345'  # Mock API key for POC
APPLICATION_ID = 'demo-app'

# Create session with auth headers
session = requests.Session()
session.headers.update({
    'Authorization': f'Bearer {API_KEY}',
    'Content-Type': 'application/json'
})


def print_section(title):
    """Print section header"""
    print('\n' + '=' * 80)
    print(f'  {title}')
    print('=' * 80 + '\n')


def test_health_check():
    """Test 1: Health check"""
    print_section('TEST 1: Health Check')

    try:
        response = session.get(f'{DASHBOARD_URL}/api/integration/health')
        response.raise_for_status()

        result = response.json()
        print('✓ Integration API is healthy')
        print(f'  Service: {result["service"]}')
        print(f'  Status: {result["status"]}')
        print(f'  Timestamp: {result["timestamp"]}')
        return True
    except Exception as e:
        print(f'✗ Health check failed: {str(e)}')
        return False


def test_register_fields():
    """Test 2: Register fields"""
    print_section('TEST 2: Register Fields')

    # Sample input fields
    input_fields = [
        {
            'type': 'input_field',
            'fieldName': 'username',
            'fieldType': 'text',
            'location': {
                'page': '/login',
                'component': 'LoginForm'
            },
            'sensitivity': 'medium',
            'currentEncryption': {
                'enabled': True,
                'type': 'TLS 1.3',
                'side': 'client'
            }
        },
        {
            'type': 'input_field',
            'fieldName': 'password',
            'fieldType': 'password',
            'location': {
                'page': '/login',
                'component': 'LoginForm'
            },
            'sensitivity': 'critical',
            'currentEncryption': {
                'enabled': True,
                'type': 'Kyber-768',
                'side': 'client'
            }
        },
        {
            'type': 'input_field',
            'fieldName': 'creditCard',
            'fieldType': 'text',
            'location': {
                'page': '/checkout',
                'component': 'PaymentForm'
            },
            'sensitivity': 'critical',
            'currentEncryption': {
                'enabled': True,
                'type': 'AES-256-GCM',
                'side': 'client'
            }
        }
    ]

    # Sample output fields
    output_fields = [
        {
            'type': 'output_field',
            'fieldName': 'userProfile',
            'fieldType': 'object',
            'destination': {
                'type': 'database',
                'table': 'users',
                'column': 'profile_data'
            },
            'sensitivity': 'high',
            'currentEncryption': {
                'enabled': True,
                'type': 'AES-256-GCM',
                'side': 'server'
            },
            'estimatedSize': '2.3 KB'
        },
        {
            'type': 'output_field',
            'fieldName': 'monthlyReport.pdf',
            'fieldType': 'file',
            'destination': {
                'type': 'user_download',
                'endpoint': '/api/reports/monthly'
            },
            'sensitivity': 'medium',
            'currentEncryption': {
                'enabled': False,
                'type': None,
                'side': None
            },
            'estimatedSize': '1.5 MB'
        }
    ]

    all_fields = input_fields + output_fields

    try:
        response = session.post(
            f'{DASHBOARD_URL}/api/integration/fields/register',
            json={
                'applicationId': APPLICATION_ID,
                'fields': all_fields
            }
        )
        response.raise_for_status()

        result = response.json()
        print(f'✓ Registered {result["fieldsRegistered"]} fields')
        print(f'  - Input fields: {result["totalInputFields"]}')
        print(f'  - Output fields: {result["totalOutputFields"]}')
        print(f'  - Timestamp: {result["timestamp"]}')
        return True
    except Exception as e:
        print(f'✗ Field registration failed: {str(e)}')
        return False


def test_list_fields():
    """Test 3: List registered fields"""
    print_section('TEST 3: List Registered Fields')

    try:
        response = session.get(
            f'{DASHBOARD_URL}/api/integration/fields/list',
            params={'applicationId': APPLICATION_ID}
        )
        response.raise_for_status()

        result = response.json()
        print(f'✓ Retrieved field list for {result["applicationId"]}')
        print(f'\n  Input Fields ({len(result["inputFields"])}):')
        for field in result['inputFields']:
            enc = field['currentEncryption']
            print(f'    - {field["fieldName"]} ({field["fieldType"]})')
            print(f'      Encryption: {enc["type"] if enc["enabled"] else "None"} ({enc["side"]})')

        print(f'\n  Output Fields ({len(result["outputFields"])}):')
        for field in result['outputFields']:
            enc = field['currentEncryption']
            print(f'    - {field["fieldName"]} ({field["fieldType"]})')
            print(f'      Encryption: {enc["type"] if enc["enabled"] else "None"} ({enc["side"]})')
            print(f'      Destination: {field["destination"]["type"]}')

        return True
    except Exception as e:
        print(f'✗ List fields failed: {str(e)}')
        return False


def test_config_update():
    """Test 4: Send configuration update"""
    print_section('TEST 4: Send Configuration Update')

    # Simulate dashboard sending encryption config change
    changes = [
        {
            'fieldName': 'creditCard',
            'action': 'update_encryption',
            'newConfig': {
                'encryptionType': 'Kyber-768',
                'encryptionSide': 'client',
                'keyRotation': '30d'
            }
        },
        {
            'fieldName': 'monthlyReport.pdf',
            'action': 'enable_encryption',
            'newConfig': {
                'encryptionType': 'AES-256-GCM',
                'encryptionSide': 'server'
            }
        }
    ]

    try:
        response = session.post(
            f'{DASHBOARD_URL}/api/integration/config/update',
            json={
                'applicationId': APPLICATION_ID,
                'changes': changes
            }
        )
        response.raise_for_status()

        result = response.json()
        print(f'✓ Configuration update created')
        print(f'  - Change ID: {result["changeId"]}')
        print(f'  - Status: {result["status"]}')
        print(f'  - Message: {result["message"]}')

        # Return change ID for next test
        return result['changeId']
    except Exception as e:
        print(f'✗ Config update failed: {str(e)}')
        return None


def test_confirm_config():
    """Test 5: Confirm configuration was applied"""
    print_section('TEST 5: Confirm Configuration Applied')

    # First, send a config update to get a change ID
    print('Creating configuration change...')
    change_id = test_config_update()

    if not change_id:
        print('✗ Could not create config change for testing')
        return False

    print('\nSimulating application applying changes...\n')

    # Simulate application confirming the changes
    results = [
        {
            'fieldName': 'creditCard',
            'status': 'applied',
            'message': 'Encryption updated to Kyber-768'
        },
        {
            'fieldName': 'monthlyReport.pdf',
            'status': 'applied',
            'message': 'Encryption enabled with AES-256-GCM'
        }
    ]

    try:
        response = session.post(
            f'{DASHBOARD_URL}/api/integration/config/confirm',
            json={
                'changeId': change_id,
                'results': results
            }
        )
        response.raise_for_status()

        result = response.json()
        print(f'✓ Configuration changes confirmed')
        print(f'  - Change ID: {result["changeId"]}')
        print(f'  - Status: {result["status"]}')
        print(f'  - Message: {result["message"]}')
        return True
    except Exception as e:
        print(f'✗ Confirm config failed: {str(e)}')
        return False


def test_encryption_keys():
    """Test 6: Generate encryption keys"""
    print_section('TEST 6: Generate Encryption Keys')

    encryption_types = ['Kyber-768', 'AES-256-GCM', 'TLS 1.3']

    for enc_type in encryption_types:
        try:
            response = session.post(
                f'{DASHBOARD_URL}/api/integration/encryption/keys',
                json={'encryptionType': enc_type}
            )
            response.raise_for_status()

            result = response.json()
            print(f'✓ Generated keys for {enc_type}')
            print(f'  - Expires: {result["expiresAt"]}')
            print(f'  - Rotation: {result["rotationPolicy"]}')
        except Exception as e:
            print(f'✗ Key generation failed for {enc_type}: {str(e)}')
            return False

    return True


def test_statistics():
    """Test 7: Report statistics"""
    print_section('TEST 7: Report Field Statistics')

    statistics = {
        'applicationId': APPLICATION_ID,
        'timestamp': datetime.utcnow().isoformat(),
        'statistics': {
            'totalFields': 15,
            'encryptedFields': 12,
            'unencryptedFields': 3,
            'dataTransferred': '45.2 MB',
            'encryptionPerformance': {
                'avgEncryptionTime': '2.3ms',
                'avgDecryptionTime': '1.8ms'
            }
        }
    }

    try:
        response = session.post(
            f'{DASHBOARD_URL}/api/integration/fields/statistics',
            json=statistics
        )
        response.raise_for_status()

        result = response.json()
        print(f'✓ Statistics reported successfully')
        print(f'  - Received: {result["received"]}')
        print(f'  - Timestamp: {result["timestamp"]}')
        return True
    except Exception as e:
        print(f'✗ Statistics reporting failed: {str(e)}')
        return False


def main():
    """Run all tests"""
    print('\n' + '╔' + '═' * 78 + '╗')
    print('║' + ' ' * 20 + 'QuantumGuard Integration Test Suite' + ' ' * 23 + '║')
    print('╚' + '═' * 78 + '╝')

    print(f'\n📋 Configuration:')
    print(f'  - Dashboard: {DASHBOARD_URL}')
    print(f'  - Application: {APPLICATION_ID}')
    print(f'  - API Key: {API_KEY[:20]}...')

    # Run tests
    tests = [
        ('Health Check', test_health_check),
        ('Register Fields', test_register_fields),
        ('List Fields', test_list_fields),
        ('Configuration Update', test_config_update),
        ('Confirm Configuration', test_confirm_config),
        ('Generate Encryption Keys', test_encryption_keys),
        ('Report Statistics', test_statistics)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            # Skip the result for tests 4 and 5 as they're combined
            if test_name == 'Configuration Update':
                continue

            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f'\n✗ Test "{test_name}" crashed: {str(e)}')
            results.append((test_name, False))

    # Print summary
    print_section('TEST SUMMARY')

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = '✓ PASS' if result else '✗ FAIL'
        print(f'  {status}: {test_name}')

    print(f'\n  Total: {passed}/{total} tests passed')

    if passed == total:
        print('\n  🎉 All tests passed! Integration is working correctly.')
    else:
        print(f'\n  ⚠️  {total - passed} test(s) failed. Check the output above.')

    print('\n' + '=' * 80 + '\n')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\n\n⚠️  Tests interrupted by user')
    except Exception as e:
        print(f'\n✗ Fatal error: {str(e)}')
