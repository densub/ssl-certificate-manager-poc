import { useState } from 'react';
import './EncryptionSelector.css';

function EncryptionSelector({ layer, onClose, onSave }) {
  const [selectedType, setSelectedType] = useState(layer?.encryptionType || 'tls13');

  const encryptionOptions = [
    {
      id: 'kyber',
      name: 'Kyber (Post-Quantum)',
      description: 'Quantum-resistant encryption using lattice-based cryptography',
      keySize: '3072-bit equivalent',
      protocol: 'Kyber-768',
      security: 'Quantum-Proof',
      recommended: true,
      icon: '🔮'
    },
    {
      id: 'tls13',
      name: 'TLS 1.3',
      description: 'Latest TLS protocol with modern cipher suites',
      keySize: '256-bit',
      protocol: 'TLS 1.3',
      security: 'High Security',
      recommended: true,
      icon: '🔒'
    },
    {
      id: 'tls12',
      name: 'TLS 1.2',
      description: 'Standard TLS protocol, widely compatible',
      keySize: '256-bit',
      protocol: 'TLS 1.2',
      security: 'Standard Security',
      recommended: false,
      icon: '🔐'
    },
    {
      id: 'aes256',
      name: 'AES-256-GCM',
      description: 'Strong symmetric encryption for data at rest',
      keySize: '256-bit',
      protocol: 'AES-256-GCM',
      security: 'High Security',
      recommended: true,
      icon: '🛡️'
    }
  ];

  const handleSave = () => {
    const selected = encryptionOptions.find(opt => opt.id === selectedType);
    onSave({
      ...layer,
      encryptionType: selected.id,
      encryptionLabel: selected.name,
      keySize: selected.keySize,
      protocol: selected.protocol
    });
    onClose();
  };

  return (
    <div className="encryption-selector-overlay" onClick={onClose}>
      <div className="encryption-selector" onClick={(e) => e.stopPropagation()}>
        <div className="selector-header">
          <h2>Configure Encryption for {layer?.name}</h2>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>

        <p className="selector-description">
          Choose the encryption type that best fits your security requirements.
          Quantum-proof options protect against future quantum computing threats.
        </p>

        <div className="encryption-options">
          {encryptionOptions.map((option) => (
            <div
              key={option.id}
              className={`encryption-option ${selectedType === option.id ? 'selected' : ''} ${option.recommended ? 'recommended' : ''}`}
              onClick={() => setSelectedType(option.id)}
            >
              {option.recommended && (
                <span className="recommended-badge">Recommended</span>
              )}
              <div className="option-icon">{option.icon}</div>
              <div className="option-content">
                <h3>{option.name}</h3>
                <p className="option-description">{option.description}</p>
                <div className="option-specs">
                  <div className="spec">
                    <span className="spec-label">Key Size:</span>
                    <span className="spec-value">{option.keySize}</span>
                  </div>
                  <div className="spec">
                    <span className="spec-label">Protocol:</span>
                    <span className="spec-value">{option.protocol}</span>
                  </div>
                  <div className="spec">
                    <span className="spec-label">Security:</span>
                    <span className="spec-value">{option.security}</span>
                  </div>
                </div>
              </div>
              <div className="selection-indicator">
                {selectedType === option.id && <span className="checkmark">✓</span>}
              </div>
            </div>
          ))}
        </div>

        <div className="selector-actions">
          <button className="btn btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button className="btn btn-primary" onClick={handleSave}>
            Apply Encryption
          </button>
        </div>

        <div className="selector-note">
          <strong>Note:</strong> After applying, QuantumGuard will automatically obtain and
          configure the necessary certificates from trusted providers. No manual setup required.
        </div>
      </div>
    </div>
  );
}

export default EncryptionSelector;
