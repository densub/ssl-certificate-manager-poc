import { useState } from 'react';
import './CertificateList.css';

function CertificateList({ certificates, loading, error, onRefresh, onSwitch }) {
  const [expandedCert, setExpandedCert] = useState(null);

  const getStatusBadge = (status) => {
    const statusConfig = {
      healthy: { label: 'Healthy', className: 'status-healthy' },
      warning: { label: 'Warning', className: 'status-warning' },
      critical: { label: 'Critical', className: 'status-critical' },
      expired: { label: 'Expired', className: 'status-expired' },
    };

    const config = statusConfig[status] || statusConfig.warning;
    return <span className={`status-badge ${config.className}`}>{config.label}</span>;
  };

  const getSecurityScoreBadge = (score) => {
    let className = 'score-good';
    if (score < 60) className = 'score-poor';
    else if (score < 80) className = 'score-fair';

    return <span className={`security-score ${className}`}>{score}/100</span>;
  };

  const toggleExpanded = (filename) => {
    setExpandedCert(expandedCert === filename ? null : filename);
  };

  if (loading) {
    return (
      <div className="certificate-list">
        <div className="loading-container">
          <div className="spinner"></div>
          <p>Loading certificates...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="certificate-list">
        <div className="error-message">
          <p>{error}</p>
          <button onClick={onRefresh} className="btn btn-secondary">
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="certificate-list">
      <div className="list-header">
        <h2>Your SSL Certificates</h2>
        <button onClick={onRefresh} className="btn btn-secondary">
          Refresh
        </button>
      </div>

      {certificates.length === 0 ? (
        <div className="empty-state">
          <p>No certificates uploaded yet.</p>
          <p>Upload your first certificate to get started!</p>
        </div>
      ) : (
        <div className="certificates-grid">
          {certificates.map((cert) => (
            <div key={cert.filename} className="certificate-card">
              <div className="card-header" onClick={() => toggleExpanded(cert.filename)}>
                <div className="card-title">
                  <h3>{cert.analysis.subject}</h3>
                  <p className="filename">{cert.filename}</p>
                </div>
                <div className="card-status">
                  {getStatusBadge(cert.analysis.status)}
                  {getSecurityScoreBadge(cert.analysis.security_score)}
                </div>
              </div>

              <div className="card-body">
                <div className="info-row">
                  <span className="label">Issuer:</span>
                  <span className="value">{cert.analysis.issuer}</span>
                </div>
                <div className="info-row">
                  <span className="label">Valid Until:</span>
                  <span className="value">
                    {new Date(cert.analysis.valid_until).toLocaleDateString()}
                    <span className={cert.analysis.days_until_expiry < 30 ? 'text-warning' : ''}>
                      {' '}({cert.analysis.days_until_expiry} days)
                    </span>
                  </span>
                </div>
                <div className="info-row">
                  <span className="label">Key Type:</span>
                  <span className="value">
                    {cert.analysis.key_type} ({cert.analysis.key_size} bits)
                  </span>
                </div>
                <div className="info-row">
                  <span className="label">Signature:</span>
                  <span className="value">{cert.analysis.signature_algorithm}</span>
                </div>

                {expandedCert === cert.filename && (
                  <div className="expanded-details">
                    {cert.analysis.issues && cert.analysis.issues.length > 0 && (
                      <div className="issues-section">
                        <h4>Security Issues</h4>
                        <ul className="issues-list">
                          {cert.analysis.issues.map((issue, idx) => (
                            <li key={idx} className="issue-item">
                              {issue}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {cert.analysis.recommendations && cert.analysis.recommendations.length > 0 && (
                      <div className="recommendations-section">
                        <h4>Recommendations</h4>
                        <ul className="recommendations-list">
                          {cert.analysis.recommendations.map((rec, idx) => (
                            <li key={idx} className="recommendation-item">
                              {rec}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="card-actions">
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => toggleExpanded(cert.filename)}
                >
                  {expandedCert === cert.filename ? 'Hide Details' : 'Show Details'}
                </button>
                <button
                  className="btn btn-primary btn-sm"
                  onClick={() => onSwitch(cert)}
                >
                  Use This Certificate
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default CertificateList;
