import { useState } from 'react';
import './FieldEncryptionSelector.css';

function FieldEncryptionSelector({ field, onClose, onSave, fieldCategory = 'input' }) {
  const [selectedType, setSelectedType] = useState(field?.encryptionType || 'TLS 1.3');
  const [selectedSide, setSelectedSide] = useState(field?.encryptionSide || 'server');

  const encryptionOptions = [
    {
      id: 'kyber',
      name: 'Kyber-768',
      description: 'Quantum-resistant encryption using lattice-based cryptography',
      security: 'Quantum-Proof',
      recommended: true,
      icon: '🔮',
      clientSupport: true,
      serverSupport: true
    },
    {
      id: 'aes256',
      name: 'AES-256-GCM',
      description: 'Strong symmetric encryption for data at rest and in transit',
      security: 'High Security',
      recommended: true,
      icon: '🛡️',
      clientSupport: true,
      serverSupport: true
    },
    {
      id: 'tls13',
      name: 'TLS 1.3',
      description: 'Latest TLS protocol with modern cipher suites',
      security: 'High Security',
      recommended: true,
      icon: '🔒',
      clientSupport: true,
      serverSupport: true
    },
    {
      id: 'tls12',
      name: 'TLS 1.2',
      description: 'Standard TLS protocol, widely compatible',
      security: 'Standard Security',
      recommended: false,
      icon: '🔐',
      clientSupport: true,
      serverSupport: true
    }
  ];

  const selectedOption = encryptionOptions.find(opt => opt.name === selectedType) || encryptionOptions[2];

  const handleSave = () => {
    onSave({
      ...field,
      encryptionType: selectedType,
      encryptionSide: selectedSide
    });
    onClose();
  };

  return (
    <div className="field-encryption-selector-overlay" onClick={onClose}>
      <div className="field-encryption-selector" onClick={(e) => e.stopPropagation()}>
        <div className="selector-header">
          <h2>Configure Encryption for "{field?.fieldName}"</h2>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>

        <div className="field-info-banner">
          <div className="info-item">
            <span className="info-label">Field Type:</span>
            <span className="info-value">{field?.fieldType}</span>
          </div>
          <div className="info-item">
            <span className="info-label">Category:</span>
            <span className="info-value">{fieldCategory === 'input' ? 'Input Field' : 'Output Field/File'}</span>
          </div>
          {field?.destination && (
            <div className="info-item">
              <span className="info-label">Destination:</span>
              <span className="info-value">{field.destination}</span>
            </div>
          )}
        </div>

        <div className="selector-section">
          <h3>Encryption Type</h3>
          <p className="section-description">
            Choose the encryption algorithm that best fits your security requirements.
          </p>

          <div className="encryption-options-compact">
            {encryptionOptions.map((option) => (
              <div
                key={option.id}
                className={`encryption-option-compact ${selectedType === option.name ? 'selected' : ''} ${option.recommended ? 'recommended' : ''}`}
                onClick={() => setSelectedType(option.name)}
              >
                {option.recommended && (
                  <span className="recommended-badge-small">Recommended</span>
                )}
                <div className="option-icon-small">{option.icon}</div>
                <div className="option-content-compact">
                  <h4>{option.name}</h4>
                  <p className="option-description-small">{option.description}</p>
                  <span className="security-badge">{option.security}</span>
                </div>
                <div className="selection-indicator-small">
                  {selectedType === option.name && <span className="checkmark-small">✓</span>}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="selector-section">
          <h3>Encryption Side</h3>
          <p className="section-description">
            Choose where the encryption should be performed.
          </p>

          <div className="side-options">
            <div
              className={`side-option ${selectedSide === 'client' ? 'selected' : ''}`}
              onClick={() => setSelectedSide('client')}
            >
              <div className="side-icon">💻</div>
              <div className="side-content">
                <h4>Client-Side Encryption</h4>
                <p>Data is encrypted in the browser before transmission</p>
                <ul className="side-benefits">
                  <li>✓ Maximum privacy - server never sees unencrypted data</li>
                  <li>✓ Better for highly sensitive data</li>
                  <li>✓ User controls encryption keys</li>
                </ul>
              </div>
              <div className="selection-indicator-side">
                {selectedSide === 'client' && <span className="checkmark">✓</span>}
              </div>
            </div>

            <div
              className={`side-option ${selectedSide === 'server' ? 'selected' : ''}`}
              onClick={() => setSelectedSide('server')}
            >
              <div className="side-icon">🖥️</div>
              <div className="side-content">
                <h4>Server-Side Encryption</h4>
                <p>Data is encrypted on the server after processing</p>
                <ul className="side-benefits">
                  <li>✓ Better performance for large datasets</li>
                  <li>✓ Easier key management</li>
                  <li>✓ Server can process unencrypted data</li>
                </ul>
              </div>
              <div className="selection-indicator-side">
                {selectedSide === 'server' && <span className="checkmark">✓</span>}
              </div>
            </div>
          </div>
        </div>

        <div className="selector-actions">
          <button className="btn btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button className="btn btn-primary" onClick={handleSave}>
            Apply Configuration
          </button>
        </div>

        <div className="selector-note">
          <strong>Note:</strong> QuantumGuard will automatically configure the selected encryption
          method for this field. Changes take effect immediately.
        </div>
      </div>
    </div>
  );
}

export default FieldEncryptionSelector;
