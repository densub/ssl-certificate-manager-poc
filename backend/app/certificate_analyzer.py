from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from datetime import datetime, timezone
import os

class CertificateAnalyzer:
    """Analyzes SSL certificates and provides security recommendations"""

    def __init__(self):
        self.weak_signature_algorithms = ['md5', 'sha1']
        self.weak_key_sizes = {
            'rsa': 2048,
            'dsa': 2048,
            'ec': 256
        }

    def analyze_certificate(self, cert_path):
        """Analyze a certificate file and return detailed information"""
        try:
            with open(cert_path, 'rb') as f:
                cert_data = f.read()

            # Try to load as PEM first
            try:
                cert = x509.load_pem_x509_certificate(cert_data, default_backend())
            except:
                # Try DER format
                cert = x509.load_der_x509_certificate(cert_data, default_backend())

            # Extract certificate information
            subject = cert.subject
            issuer = cert.issuer
            not_before = cert.not_valid_before_utc
            not_after = cert.not_valid_after_utc

            # Get subject details
            subject_cn = subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
            subject_common_name = subject_cn[0].value if subject_cn else 'N/A'

            # Get issuer details
            issuer_cn = issuer.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
            issuer_common_name = issuer_cn[0].value if issuer_cn else 'N/A'

            # Analyze key
            public_key = cert.public_key()
            key_type = public_key.__class__.__name__
            key_size = public_key.key_size if hasattr(public_key, 'key_size') else 'N/A'

            # Analyze signature algorithm
            sig_algorithm = cert.signature_algorithm_oid._name

            # Calculate days until expiry
            now = datetime.now(timezone.utc)
            days_until_expiry = (not_after - now).days

            # Generate security analysis
            security_score, issues, recommendations = self._analyze_security(
                cert, key_type, key_size, sig_algorithm, days_until_expiry
            )

            return {
                'subject': subject_common_name,
                'issuer': issuer_common_name,
                'valid_from': not_before.isoformat(),
                'valid_until': not_after.isoformat(),
                'days_until_expiry': days_until_expiry,
                'key_type': key_type,
                'key_size': key_size,
                'signature_algorithm': sig_algorithm,
                'security_score': security_score,
                'issues': issues,
                'recommendations': recommendations,
                'status': self._get_status(days_until_expiry, security_score)
            }
        except Exception as e:
            print(f"Error analyzing certificate: {str(e)}")
            return None

    def _analyze_security(self, cert, key_type, key_size, sig_algorithm, days_until_expiry):
        """Analyze certificate security and generate recommendations"""
        issues = []
        recommendations = []
        score = 100

        # Check expiry
        if days_until_expiry < 0:
            issues.append('Certificate has expired')
            recommendations.append('Renew the certificate immediately')
            score -= 50
        elif days_until_expiry < 30:
            issues.append(f'Certificate expires in {days_until_expiry} days')
            recommendations.append('Renew the certificate soon to avoid service disruption')
            score -= 20
        elif days_until_expiry < 90:
            issues.append(f'Certificate expires in {days_until_expiry} days')
            recommendations.append('Plan for certificate renewal')
            score -= 10

        # Check signature algorithm
        sig_algo_lower = sig_algorithm.lower()
        if any(weak in sig_algo_lower for weak in self.weak_signature_algorithms):
            issues.append(f'Weak signature algorithm: {sig_algorithm}')
            recommendations.append('Use SHA-256 or stronger signature algorithm')
            score -= 30

        # Check key size
        if isinstance(key_size, int):
            if 'RSA' in key_type.upper():
                if key_size < 2048:
                    issues.append(f'Weak RSA key size: {key_size} bits')
                    recommendations.append('Use at least 2048-bit RSA keys (4096-bit recommended)')
                    score -= 30
                elif key_size < 4096:
                    recommendations.append('Consider upgrading to 4096-bit RSA keys for better security')
                    score -= 5
            elif 'EC' in key_type.upper() or 'ECDSA' in key_type.upper():
                if key_size < 256:
                    issues.append(f'Weak EC key size: {key_size} bits')
                    recommendations.append('Use at least 256-bit elliptic curve keys')
                    score -= 30

        # Check for self-signed
        try:
            if cert.issuer == cert.subject:
                issues.append('Self-signed certificate')
                recommendations.append('Use a certificate from a trusted Certificate Authority for production')
                score -= 15
        except:
            pass

        # General recommendations
        if not issues:
            recommendations.append('Certificate appears to be secure')
            recommendations.append('Continue monitoring expiration date')

        # Ensure score doesn't go below 0
        score = max(0, score)

        # Add encryption strength recommendation
        if score >= 80:
            recommendations.append('Certificate meets modern security standards')
        elif score >= 60:
            recommendations.append('Consider upgrading to a stronger certificate')
        else:
            recommendations.append('Immediate action required to improve security')

        return score, issues, recommendations

    def _get_status(self, days_until_expiry, security_score):
        """Determine overall certificate status"""
        if days_until_expiry < 0:
            return 'expired'
        elif days_until_expiry < 30 or security_score < 60:
            return 'critical'
        elif days_until_expiry < 90 or security_score < 80:
            return 'warning'
        else:
            return 'healthy'
