import { useState, useEffect } from 'react';
import { certificateService } from '../services/api';
import './CertificateSwitch.css';

function CertificateSwitch({ certificates, preselectedCertificate }) {
  const [selectedCert, setSelectedCert] = useState('');
  const [selectedKey, setSelectedKey] = useState('');
  const [serverType, setServerType] = useState('nginx');
  const [domain, setDomain] = useState('example.com');
  const [switching, setSwitching] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [configuration, setConfiguration] = useState(null);

  useEffect(() => {
    if (preselectedCertificate) {
      setSelectedCert(preselectedCertificate.filename);
      // Try to find matching key file
      const keyFilename = preselectedCertificate.filename.replace(/\.(pem|crt|cer)$/, '.key');
      setSelectedKey(keyFilename);
    }
  }, [preselectedCertificate]);

  // Get list of potential key files
  const getKeyFiles = () => {
    // In a real implementation, we'd have a separate endpoint for listing key files
    // For POC, we'll allow manual entry
    return [];
  };

  const handleSwitch = async (e) => {
    e.preventDefault();

    if (!selectedCert || !selectedKey) {
      setError('Please select both certificate and private key');
      return;
    }

    try {
      setSwitching(true);
      setError(null);
      setSuccess(null);
      setConfiguration(null);

      const result = await certificateService.switchCertificate(
        selectedCert,
        selectedKey,
        serverType,
        domain
      );

      setSuccess(result.message);
      setConfiguration(result.configuration);
    } catch (err) {
      setError('Failed to switch certificate: ' + (err.response?.data?.error || err.message));
      console.error('Switch error:', err);
    } finally {
      setSwitching(false);
    }
  };

  return (
    <div className="certificate-switch">
      <h2>Switch SSL Certificate</h2>
      <p className="description">
        Configure your web server to use a different SSL certificate. The system will generate
        the appropriate configuration for your server type.
      </p>

      <form onSubmit={handleSwitch} className="switch-form">
        <div className="form-group">
          <label htmlFor="certificate">
            Select Certificate <span className="required">*</span>
          </label>
          <select
            id="certificate"
            value={selectedCert}
            onChange={(e) => setSelectedCert(e.target.value)}
            disabled={switching}
            className="form-select"
          >
            <option value="">-- Select a certificate --</option>
            {certificates.map((cert) => (
              <option key={cert.filename} value={cert.filename}>
                {cert.analysis.subject} ({cert.filename})
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="privateKey">
            Private Key Filename <span className="required">*</span>
          </label>
          <input
            type="text"
            id="privateKey"
            value={selectedKey}
            onChange={(e) => setSelectedKey(e.target.value)}
            placeholder="e.g., certificate.key"
            disabled={switching}
            className="form-input"
          />
          <p className="help-text">
            Enter the filename of the private key (must be uploaded to the server)
          </p>
        </div>

        <div className="form-group">
          <label htmlFor="serverType">
            Server Type <span className="required">*</span>
          </label>
          <select
            id="serverType"
            value={serverType}
            onChange={(e) => setServerType(e.target.value)}
            disabled={switching}
            className="form-select"
          >
            <option value="nginx">Nginx</option>
            <option value="apache">Apache</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="domain">
            Domain Name <span className="required">*</span>
          </label>
          <input
            type="text"
            id="domain"
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            placeholder="example.com"
            disabled={switching}
            className="form-input"
          />
        </div>

        {error && <div className="error-message">{error}</div>}
        {success && <div className="success-message">{success}</div>}

        <div className="form-actions">
          <button
            type="submit"
            disabled={switching || !selectedCert || !selectedKey}
            className="btn btn-primary"
          >
            {switching ? 'Generating Configuration...' : 'Generate Configuration'}
          </button>
        </div>
      </form>

      {configuration && (
        <div className="configuration-output">
          <h3>Generated {serverType} Configuration</h3>
          <div className="config-info">
            <p className="info-note">
              In production, this configuration would be automatically applied to your server.
              For this POC, you can copy the configuration below and apply it manually.
            </p>
          </div>
          <pre className="config-preview">
            <code>{configuration}</code>
          </pre>
          <button
            className="btn btn-secondary"
            onClick={() => {
              navigator.clipboard.writeText(configuration);
              alert('Configuration copied to clipboard!');
            }}
          >
            Copy to Clipboard
          </button>
        </div>
      )}
    </div>
  );
}

export default CertificateSwitch;
