import { useState } from 'react';
import './EncryptionTopology.css';

function EncryptionTopology({ layers, onLayerClick }) {
  const getEncryptionIcon = (type) => {
    switch (type) {
      case 'kyber':
        return '🔮';
      case 'tls13':
        return '🔒';
      case 'tls12':
        return '🔐';
      case 'aes256':
        return '🛡️';
      case 'none':
        return '⚠️';
      default:
        return '🔒';
    }
  };

  const getEncryptionStatus = (type) => {
    if (type === 'kyber') return 'quantum-proof';
    if (type === 'tls13' || type === 'aes256') return 'secure';
    if (type === 'tls12') return 'standard';
    return 'insecure';
  };

  return (
    <div className="encryption-topology">
      <h2>Encryption Layer Overview</h2>
      <div className="topology-container">
        {layers.map((layer, index) => (
          <div key={layer.id} className="layer-wrapper">
            <div
              className={`layer-card ${getEncryptionStatus(layer.encryptionType)}`}
              onClick={() => onLayerClick(layer)}
            >
              <div className="layer-icon">
                {getEncryptionIcon(layer.encryptionType)}
              </div>
              <div className="layer-info">
                <h3>{layer.name}</h3>
                <p className="layer-description">{layer.description}</p>
                <div className="encryption-badge">
                  <span className="encryption-type">{layer.encryptionLabel}</span>
                  {layer.encryptionType === 'kyber' && (
                    <span className="quantum-badge">Quantum-Proof</span>
                  )}
                </div>
                <div className="layer-stats">
                  <div className="stat">
                    <span className="stat-label">Key Size:</span>
                    <span className="stat-value">{layer.keySize}</span>
                  </div>
                  <div className="stat">
                    <span className="stat-label">Protocol:</span>
                    <span className="stat-value">{layer.protocol}</span>
                  </div>
                </div>
              </div>
              <button className="configure-btn">Configure</button>
            </div>
            {index < layers.length - 1 && (
              <div className="connection-arrow">
                <svg width="60" height="60" viewBox="0 0 60 60">
                  <path
                    d="M 30 10 L 30 50 M 20 40 L 30 50 L 40 40"
                    stroke="currentColor"
                    strokeWidth="3"
                    fill="none"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
                <span className="connection-label">Encrypted</span>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default EncryptionTopology;
