import { useState, useEffect } from 'react';
import './CertificateConfigurator.css';

function CertificateConfigurator({ layer, onClose, onSave, applicationId }) {
  const [config, setConfig] = useState({
    validationLevel: 'DV',
    coverage: 'single',
    keyAlgorithm: 'RSA',
    tlsVersion: 'TLS 1.3',
    cipherPreference: 'AES-GCM'
  });

  const [currentConfig, setCurrentConfig] = useState(null);
  const [loadingCurrentConfig, setLoadingCurrentConfig] = useState(true);

  // Fetch current certificate configuration
  useEffect(() => {
    if (applicationId) {
      fetch(`http://localhost:5001/api/certificates/config/${applicationId}`)
        .then(res => res.json())
        .then(data => {
          if (data.success && data.hasConfiguration) {
            setCurrentConfig(data.certificateConfig);
            // Pre-populate form with current config
            setConfig({
              validationLevel: data.certificateConfig.validationLevel || 'DV',
              coverage: data.certificateConfig.coverage || 'single',
              keyAlgorithm: data.certificateConfig.keyAlgorithm || 'RSA',
              tlsVersion: data.certificateConfig.tlsVersion || 'TLS 1.3',
              cipherPreference: data.certificateConfig.cipherPreference || 'AES-GCM'
            });
          }
          setLoadingCurrentConfig(false);
        })
        .catch(err => {
          console.error('Failed to load certificate config:', err);
          setLoadingCurrentConfig(false);
        });
    } else {
      setLoadingCurrentConfig(false);
    }
  }, [applicationId]);

  const validationLevels = [
    {
      id: 'DV',
      name: 'Domain Validation (DV)',
      description: 'Basic domain ownership verification',
      time: '5 minutes',
      security: 'Standard',
      icon: '🔐'
    },
    {
      id: 'OV',
      name: 'Organization Validation (OV)',
      description: 'Domain + Organization identity verification',
      time: '1-3 days',
      security: 'Enhanced',
      icon: '🏢'
    },
    {
      id: 'EV',
      name: 'Extended Validation (EV)',
      description: 'Maximum validation with green address bar',
      time: '3-5 days',
      security: 'Maximum',
      icon: '✅'
    }
  ];

  const coverageOptions = [
    {
      id: 'single',
      name: 'Single Domain',
      description: 'Protects one domain (e.g., example.com)',
      example: 'example.com',
      icon: '🌐'
    },
    {
      id: 'wildcard',
      name: 'Wildcard',
      description: 'Protects domain and all subdomains',
      example: '*.example.com',
      icon: '🌟'
    },
    {
      id: 'multi',
      name: 'Multi-Domain',
      description: 'Protects multiple different domains',
      example: 'example.com, example.org',
      icon: '🌍'
    },
    {
      id: 'multi-wildcard',
      name: 'Multi-Domain Wildcard',
      description: 'Multiple domains with wildcard support',
      example: '*.example.com, *.example.org',
      icon: '🚀'
    }
  ];

  const keyAlgorithms = [
    {
      id: 'RSA',
      name: 'RSA',
      description: 'Most compatible, widely supported',
      keySize: '2048/4096-bit',
      performance: 'Standard',
      icon: '🔑'
    },
    {
      id: 'ECDSA',
      name: 'ECDSA',
      description: 'Modern, faster with smaller keys',
      keySize: '256/384-bit',
      performance: 'High',
      icon: '⚡'
    }
  ];

  const tlsVersions = [
    {
      id: 'TLS 1.2',
      name: 'TLS 1.2',
      description: 'Standard protocol, wide compatibility',
      security: 'Standard',
      recommended: false,
      icon: '🔐'
    },
    {
      id: 'TLS 1.3',
      name: 'TLS 1.3',
      description: 'Latest protocol, better security and performance',
      security: 'Enhanced',
      recommended: true,
      icon: '🔒'
    }
  ];

  const cipherPreferences = [
    {
      id: 'AES-GCM',
      name: 'AES-GCM',
      description: 'Industry standard, hardware accelerated',
      performance: 'High',
      compatibility: 'Universal',
      icon: '🛡️'
    },
    {
      id: 'CHACHA20-POLY1305',
      name: 'CHACHA20-POLY1305',
      description: 'Modern cipher, excellent for mobile devices',
      performance: 'Very High',
      compatibility: 'Modern Browsers',
      icon: '⚡'
    }
  ];

  const handleConfigChange = (field, value) => {
    setConfig(prev => ({ ...prev, [field]: value }));
  };

  const handleApply = () => {
    onSave({
      ...layer,
      certificateConfig: config,
      encryptionType: config.tlsVersion === 'TLS 1.3' ? 'tls13' : 'tls12',
      encryptionLabel: config.tlsVersion,
      keySize: config.keyAlgorithm === 'RSA' ? '2048-bit' : '256-bit',
      protocol: config.tlsVersion
    });
    onClose();
  };

  return (
    <div className="certificate-configurator-overlay" onClick={onClose}>
      <div className="certificate-configurator" onClick={(e) => e.stopPropagation()}>
        <div className="configurator-header">
          <h2>Configure SSL/TLS Certificate for {layer?.name}</h2>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>

        <p className="configurator-description">
          Configure your SSL/TLS certificate and encryption settings.
          QuantumGuard will automatically obtain and install the certificate on your server.
        </p>

        {/* Current Certificate Configuration Display */}
        {currentConfig && (
          <div className="current-config-banner">
            <div className="current-config-header">
              <h3>📜 Current Certificate Configuration</h3>
              <span className="config-status" style={{background: currentConfig.status === 'active' ? '#4caf50' : '#ff9800', color: 'white', padding: '4px 12px', borderRadius: '12px', fontSize: '0.85em'}}>
                {currentConfig.status === 'active' ? '✓ Active' : '⚠ ' + currentConfig.status}
              </span>
            </div>
            <div className="current-config-grid">
              <div className="config-detail">
                <span className="config-label">Domain:</span>
                <span className="config-value">{currentConfig.domain}</span>
              </div>
              <div className="config-detail">
                <span className="config-label">Validation:</span>
                <span className="config-value">{currentConfig.validationLevel}</span>
              </div>
              <div className="config-detail">
                <span className="config-label">Coverage:</span>
                <span className="config-value">{currentConfig.coverage}</span>
              </div>
              <div className="config-detail">
                <span className="config-label">Algorithm:</span>
                <span className="config-value">{currentConfig.keyAlgorithm}</span>
              </div>
              <div className="config-detail">
                <span className="config-label">TLS Version:</span>
                <span className="config-value">{currentConfig.tlsVersion}</span>
              </div>
              <div className="config-detail">
                <span className="config-label">Cipher:</span>
                <span className="config-value">{currentConfig.cipherPreference}</span>
              </div>
              {currentConfig.deployedAt && (
                <div className="config-detail" style={{gridColumn: '1 / -1'}}>
                  <span className="config-label">Last Deployed:</span>
                  <span className="config-value">{new Date(currentConfig.deployedAt).toLocaleString()}</span>
                </div>
              )}
            </div>
            <p style={{marginTop: '12px', fontSize: '0.9em', color: '#666'}}>
              💡 The form below is pre-filled with your current settings. Change any option to deploy a new certificate.
            </p>
          </div>
        )}

        <div className="config-sections">
          {/* Validation Level */}
          <div className="config-section">
            <h3>1. Choose Validation Level</h3>
            <div className="options-grid">
              {validationLevels.map((level) => (
                <div
                  key={level.id}
                  className={`config-option ${config.validationLevel === level.id ? 'selected' : ''}`}
                  onClick={() => handleConfigChange('validationLevel', level.id)}
                >
                  <div className="option-icon">{level.icon}</div>
                  <div className="option-content">
                    <h4>{level.name}</h4>
                    <p>{level.description}</p>
                    <div className="option-meta">
                      <span>⏱️ {level.time}</span>
                      <span>🔒 {level.security}</span>
                    </div>
                  </div>
                  {config.validationLevel === level.id && (
                    <div className="checkmark">✓</div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Coverage */}
          <div className="config-section">
            <h3>2. Choose Coverage</h3>
            <div className="options-grid">
              {coverageOptions.map((option) => (
                <div
                  key={option.id}
                  className={`config-option ${config.coverage === option.id ? 'selected' : ''}`}
                  onClick={() => handleConfigChange('coverage', option.id)}
                >
                  <div className="option-icon">{option.icon}</div>
                  <div className="option-content">
                    <h4>{option.name}</h4>
                    <p>{option.description}</p>
                    <code className="option-example">{option.example}</code>
                  </div>
                  {config.coverage === option.id && (
                    <div className="checkmark">✓</div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Key Algorithm */}
          <div className="config-section">
            <h3>3. Choose Key Algorithm</h3>
            <div className="options-grid">
              {keyAlgorithms.map((algo) => (
                <div
                  key={algo.id}
                  className={`config-option ${config.keyAlgorithm === algo.id ? 'selected' : ''}`}
                  onClick={() => handleConfigChange('keyAlgorithm', algo.id)}
                >
                  <div className="option-icon">{algo.icon}</div>
                  <div className="option-content">
                    <h4>{algo.name}</h4>
                    <p>{algo.description}</p>
                    <div className="option-meta">
                      <span>🔑 {algo.keySize}</span>
                      <span>⚡ {algo.performance}</span>
                    </div>
                  </div>
                  {config.keyAlgorithm === algo.id && (
                    <div className="checkmark">✓</div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* TLS Version */}
          <div className="config-section">
            <h3>4. Choose TLS Version</h3>
            <div className="options-grid">
              {tlsVersions.map((version) => (
                <div
                  key={version.id}
                  className={`config-option ${config.tlsVersion === version.id ? 'selected' : ''} ${version.recommended ? 'recommended' : ''}`}
                  onClick={() => handleConfigChange('tlsVersion', version.id)}
                >
                  {version.recommended && (
                    <span className="recommended-badge">Recommended</span>
                  )}
                  <div className="option-icon">{version.icon}</div>
                  <div className="option-content">
                    <h4>{version.name}</h4>
                    <p>{version.description}</p>
                    <div className="option-meta">
                      <span>🔒 {version.security}</span>
                    </div>
                  </div>
                  {config.tlsVersion === version.id && (
                    <div className="checkmark">✓</div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Cipher Preference */}
          <div className="config-section">
            <h3>5. Choose Cipher Preference</h3>
            <div className="options-grid">
              {cipherPreferences.map((cipher) => (
                <div
                  key={cipher.id}
                  className={`config-option ${config.cipherPreference === cipher.id ? 'selected' : ''}`}
                  onClick={() => handleConfigChange('cipherPreference', cipher.id)}
                >
                  <div className="option-icon">{cipher.icon}</div>
                  <div className="option-content">
                    <h4>{cipher.name}</h4>
                    <p>{cipher.description}</p>
                    <div className="option-meta">
                      <span>⚡ {cipher.performance}</span>
                      <span>🌐 {cipher.compatibility}</span>
                    </div>
                  </div>
                  {config.cipherPreference === cipher.id && (
                    <div className="checkmark">✓</div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Configuration Summary */}
        <div className="config-summary">
          <h3>Configuration Summary</h3>
          <div className="summary-items">
            <div className="summary-item">
              <span className="summary-label">Validation Level:</span>
              <span className="summary-value">{config.validationLevel}</span>
            </div>
            <div className="summary-item">
              <span className="summary-label">Coverage:</span>
              <span className="summary-value">
                {coverageOptions.find(o => o.id === config.coverage)?.name}
              </span>
            </div>
            <div className="summary-item">
              <span className="summary-label">Key Algorithm:</span>
              <span className="summary-value">{config.keyAlgorithm}</span>
            </div>
            <div className="summary-item">
              <span className="summary-label">TLS Version:</span>
              <span className="summary-value">{config.tlsVersion}</span>
            </div>
            <div className="summary-item">
              <span className="summary-label">Cipher Preference:</span>
              <span className="summary-value">{config.cipherPreference}</span>
            </div>
          </div>
        </div>

        <div className="configurator-actions">
          <button className="btn btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button className="btn btn-primary" onClick={handleApply}>
            Apply Configuration & Get Certificate
          </button>
        </div>

        <div className="configurator-note">
          <strong>Note:</strong> QuantumGuard will obtain the certificate from a trusted CA,
          install it on your server, and update your nginx configuration automatically.
        </div>
      </div>
    </div>
  );
}

export default CertificateConfigurator;
