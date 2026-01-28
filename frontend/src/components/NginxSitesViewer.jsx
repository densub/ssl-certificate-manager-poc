import { useState, useEffect } from 'react';
import axios from 'axios';
import './NginxSitesViewer.css';

function NginxSitesViewer({ applicationId }) {
  const [sitesData, setSitesData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [expandedSite, setExpandedSite] = useState(null);

  useEffect(() => {
    fetchNginxSites();
  }, [applicationId]);

  const fetchNginxSites = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`http://localhost:5001/api/applications/${applicationId}/nginx-sites`);
      setSitesData(response.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to fetch Nginx sites');
      console.error('Error fetching Nginx sites:', err);
    } finally {
      setLoading(false);
    }
  };

  const getEncryptionBadge = (site) => {
    if (!site.ssl_enabled) {
      return <span className="badge badge-warning">No SSL</span>;
    }

    const tls = site.tls_version;
    if (tls === 'TLS 1.3') {
      return <span className="badge badge-success">TLS 1.3</span>;
    } else if (tls === 'TLS 1.2') {
      return <span className="badge badge-info">TLS 1.2</span>;
    } else if (tls === 'TLS 1.1') {
      return <span className="badge badge-warning">TLS 1.1 (Outdated)</span>;
    } else if (site.ssl_enabled) {
      return <span className="badge badge-info">SSL Enabled</span>;
    }

    return <span className="badge badge-danger">No Encryption</span>;
  };

  const toggleSiteDetails = (siteName) => {
    setExpandedSite(expandedSite === siteName ? null : siteName);
  };

  if (loading) {
    return (
      <div className="nginx-sites-viewer">
        <div className="loading-spinner">
          <div className="spinner"></div>
          <p>Loading Nginx configurations...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="nginx-sites-viewer">
        <div className="error-message">
          <h4>Error Loading Nginx Sites</h4>
          <p>{error}</p>
          <button onClick={fetchNginxSites} className="btn-retry">
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!sitesData || sitesData.sites.length === 0) {
    return (
      <div className="nginx-sites-viewer">
        <div className="no-sites">
          <h4>No Nginx Sites Found</h4>
          <p>No sites were discovered in /etc/nginx/sites-enabled</p>
        </div>
      </div>
    );
  }

  return (
    <div className="nginx-sites-viewer">
      <div className="sites-header">
        <h3>Nginx Site Configurations</h3>
        <div className="sites-stats">
          <div className="stat-item">
            <span className="stat-label">Total Sites:</span>
            <span className="stat-value">{sitesData.total_sites}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">SSL Enabled:</span>
            <span className="stat-value">{sitesData.ssl_enabled_sites}</span>
          </div>
        </div>
      </div>

      <div className="sites-list">
        {sitesData.sites.map((site, index) => (
          <div key={index} className={`site-card ${expandedSite === site.site_name ? 'expanded' : ''}`}>
            <div className="site-card-header" onClick={() => toggleSiteDetails(site.site_name)}>
              <div className="site-info">
                <h4 className="site-name">
                  {site.is_symlink && <span className="symlink-icon">🔗</span>}
                  {site.site_name}
                </h4>
                <div className="site-meta">
                  {site.server_names.length > 0 && (
                    <span className="server-names">
                      {site.server_names.join(', ')}
                    </span>
                  )}
                  {site.ports.length > 0 && (
                    <span className="ports">
                      Ports: {site.ports.join(', ')}
                    </span>
                  )}
                </div>
              </div>
              <div className="site-badges">
                {getEncryptionBadge(site)}
                <span className="expand-icon">
                  {expandedSite === site.site_name ? '▲' : '▼'}
                </span>
              </div>
            </div>

            {expandedSite === site.site_name && (
              <div className="site-card-details">
                <div className="detail-section">
                  <h5>Configuration Paths</h5>
                  <div className="detail-row">
                    <span className="detail-label">Enabled Path:</span>
                    <code>{site.enabled_path}</code>
                  </div>
                  {site.available_path && (
                    <div className="detail-row">
                      <span className="detail-label">Available Path:</span>
                      <code>{site.available_path}</code>
                    </div>
                  )}
                  {site.symlink_target && (
                    <div className="detail-row">
                      <span className="detail-label">Symlink Target:</span>
                      <code>{site.symlink_target}</code>
                    </div>
                  )}
                </div>

                {site.ssl_enabled && (
                  <div className="detail-section">
                    <h5>SSL Configuration</h5>
                    <div className="detail-row">
                      <span className="detail-label">TLS Version:</span>
                      <span className="detail-value">{site.tls_version || 'Not specified'}</span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">Certificate:</span>
                      <code>{site.certificate_path || 'Not configured'}</code>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">Private Key:</span>
                      <code>{site.certificate_key_path || 'Not configured'}</code>
                    </div>
                    {site.cipher_preference && (
                      <div className="detail-row">
                        <span className="detail-label">Cipher Preference:</span>
                        <span className="detail-value">{site.cipher_preference}</span>
                      </div>
                    )}
                    {site.ssl_protocols.length > 0 && (
                      <div className="detail-row">
                        <span className="detail-label">SSL Protocols:</span>
                        <span className="detail-value">{site.ssl_protocols.join(', ')}</span>
                      </div>
                    )}
                    {site.certificate_info && Object.keys(site.certificate_info).length > 0 && (
                      <div className="certificate-info">
                        <h6>Certificate Details</h6>

                        {/* Show error if certificate couldn't be analyzed */}
                        {site.certificate_info.error && (
                          <div className="cert-error">
                            <span className="error-icon">⚠️</span>
                            <span>{site.certificate_info.error}</span>
                          </div>
                        )}

                        {/* Encryption Details - PROMINENT SECTION */}
                        <div className="cert-subsection encryption-highlight">
                          <div className="cert-subsection-title encryption-title">🔐 Encryption Details</div>

                          {site.certificate_info.encryption_rating && (
                            <div className="encryption-rating-badge">
                              <span className={`rating-score ${site.certificate_info.encryption_rating.toLowerCase().replace('+', 'plus')}`}>
                                {site.certificate_info.encryption_rating}
                              </span>
                              <span className="rating-label">{site.certificate_info.encryption_strength}</span>
                            </div>
                          )}

                          {site.certificate_info.key_algorithm && (
                            <div className="detail-row">
                              <span className="detail-label">Algorithm:</span>
                              <span className="detail-value encryption-value">
                                {site.certificate_info.key_algorithm}
                                {site.certificate_info.key_size && ` (${site.certificate_info.key_size}-bit)`}
                              </span>
                            </div>
                          )}

                          {site.certificate_info.ecdsa_curve && (
                            <div className="detail-row">
                              <span className="detail-label">Elliptic Curve:</span>
                              <span className="detail-value encryption-value">{site.certificate_info.ecdsa_curve}</span>
                            </div>
                          )}

                          {site.certificate_info.signature_algorithm && (
                            <div className="detail-row">
                              <span className="detail-label">Signature Algorithm:</span>
                              <span className="detail-value">{site.certificate_info.signature_algorithm}</span>
                            </div>
                          )}

                          {site.certificate_info.rsa_exponent && (
                            <div className="detail-row">
                              <span className="detail-label">RSA Exponent:</span>
                              <span className="detail-value">{site.certificate_info.rsa_exponent}</span>
                            </div>
                          )}

                          {/* Private Key Encryption Status */}
                          {site.certificate_info.private_key_accessible !== undefined && (
                            <div className="detail-row">
                              <span className="detail-label">Private Key:</span>
                              <span className="detail-value">
                                {site.certificate_info.private_key_accessible ? (
                                  site.certificate_info.private_key_encrypted ? (
                                    <span className="key-status encrypted">
                                      🔒 Encrypted
                                      {site.certificate_info.private_key_cipher && ` (${site.certificate_info.private_key_cipher})`}
                                    </span>
                                  ) : (
                                    <span className="key-status unencrypted">
                                      ⚠️ NOT Encrypted (Security Risk!)
                                    </span>
                                  )
                                ) : (
                                  <span className="key-status inaccessible">
                                    🔐 Not Accessible (Protected)
                                  </span>
                                )}
                              </span>
                            </div>
                          )}

                          {site.certificate_info.encryption_notes && (
                            <div className="encryption-notes">
                              <span className="notes-icon">💡</span>
                              <span>{site.certificate_info.encryption_notes}</span>
                            </div>
                          )}

                          {/* Security Warning for Unencrypted Private Keys */}
                          {site.certificate_info.private_key_encrypted === false && (
                            <div className="security-warning">
                              <span className="warning-icon">⚠️</span>
                              <div>
                                <strong>Security Warning:</strong> Your private key is not encrypted!
                                Anyone with access to the file can steal your certificate.
                                Consider encrypting it with: <code>openssl rsa -in key.pem -aes256 -out key.enc.pem</code>
                              </div>
                            </div>
                          )}
                        </div>

                        {/* Basic Information */}
                        <div className="cert-subsection">
                          <div className="cert-subsection-title">Basic Information</div>

                          {site.certificate_info.subject_cn && (
                            <div className="detail-row">
                              <span className="detail-label">Common Name:</span>
                              <span className="detail-value cert-cn">{site.certificate_info.subject_cn}</span>
                            </div>
                          )}

                          {site.certificate_info.domains && site.certificate_info.domains.length > 0 && (
                            <div className="detail-row">
                              <span className="detail-label">Domains ({site.certificate_info.domains.length}):</span>
                              <span className="detail-value domains-list">
                                {site.certificate_info.domains.map((domain, idx) => (
                                  <span key={idx} className="domain-tag">{domain}</span>
                                ))}
                              </span>
                            </div>
                          )}

                          {site.certificate_info.validation_level && (
                            <div className="detail-row">
                              <span className="detail-label">Validation Level:</span>
                              <span className={`detail-value cert-validation ${site.certificate_info.validation_level.toLowerCase()}`}>
                                {site.certificate_info.validation_level}
                              </span>
                            </div>
                          )}

                          {site.certificate_info.coverage && (
                            <div className="detail-row">
                              <span className="detail-label">Coverage Type:</span>
                              <span className="detail-value">{site.certificate_info.coverage}</span>
                            </div>
                          )}
                        </div>

                        {/* Validity Period */}
                        <div className="cert-subsection">
                          <div className="cert-subsection-title">Validity Period</div>

                          {site.certificate_info.valid_from && (
                            <div className="detail-row">
                              <span className="detail-label">Valid From:</span>
                              <span className="detail-value">{site.certificate_info.valid_from}</span>
                            </div>
                          )}

                          {site.certificate_info.valid_to && (
                            <div className="detail-row">
                              <span className="detail-label">Valid Until:</span>
                              <span className="detail-value">{site.certificate_info.valid_to}</span>
                            </div>
                          )}

                          {site.certificate_info.days_until_expiry !== null && site.certificate_info.days_until_expiry !== undefined && (
                            <div className="detail-row">
                              <span className="detail-label">Status:</span>
                              <span className={`detail-value cert-status ${site.certificate_info.is_expired ? 'expired' : site.certificate_info.days_until_expiry < 30 ? 'warning' : 'valid'}`}>
                                {site.certificate_info.is_expired
                                  ? '❌ EXPIRED'
                                  : site.certificate_info.days_until_expiry < 30
                                  ? `⚠️ Expires in ${site.certificate_info.days_until_expiry} days`
                                  : `✅ Valid (${site.certificate_info.days_until_expiry} days remaining)`}
                              </span>
                            </div>
                          )}
                        </div>

                        {/* Issuer Information */}
                        {(site.certificate_info.issuer_cn || site.certificate_info.issuer_org || site.certificate_info.issuer) && (
                          <div className="cert-subsection">
                            <div className="cert-subsection-title">Issuer</div>

                            {site.certificate_info.issuer_cn && (
                              <div className="detail-row">
                                <span className="detail-label">Issuer Name:</span>
                                <span className="detail-value">{site.certificate_info.issuer_cn}</span>
                              </div>
                            )}

                            {site.certificate_info.issuer_org && (
                              <div className="detail-row">
                                <span className="detail-label">Organization:</span>
                                <span className="detail-value">{site.certificate_info.issuer_org}</span>
                              </div>
                            )}

                            {site.certificate_info.issuer_country && (
                              <div className="detail-row">
                                <span className="detail-label">Country:</span>
                                <span className="detail-value">{site.certificate_info.issuer_country}</span>
                              </div>
                            )}

                            {site.certificate_info.issuer && !site.certificate_info.issuer_cn && (
                              <div className="detail-row">
                                <span className="detail-label">Full Issuer:</span>
                                <code className="detail-value">{site.certificate_info.issuer}</code>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Subject Information */}
                        {(site.certificate_info.subject_org || site.certificate_info.subject_country || site.certificate_info.subject) && (
                          <div className="cert-subsection">
                            <div className="cert-subsection-title">Subject</div>

                            {site.certificate_info.subject_org && (
                              <div className="detail-row">
                                <span className="detail-label">Organization:</span>
                                <span className="detail-value">{site.certificate_info.subject_org}</span>
                              </div>
                            )}

                            {site.certificate_info.subject_country && (
                              <div className="detail-row">
                                <span className="detail-label">Country:</span>
                                <span className="detail-value">{site.certificate_info.subject_country}</span>
                              </div>
                            )}

                            {site.certificate_info.subject && (
                              <div className="detail-row">
                                <span className="detail-label">Full Subject:</span>
                                <code className="detail-value">{site.certificate_info.subject}</code>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Technical Details */}
                        {(site.certificate_info.version || site.certificate_info.serial_number) && (
                          <div className="cert-subsection">
                            <div className="cert-subsection-title">Technical Details</div>

                            {site.certificate_info.version && (
                              <div className="detail-row">
                                <span className="detail-label">Certificate Version:</span>
                                <span className="detail-value">{site.certificate_info.version}</span>
                              </div>
                            )}

                            {site.certificate_info.serial_number && (
                              <div className="detail-row">
                                <span className="detail-label">Serial Number:</span>
                                <code className="detail-value serial-number">{site.certificate_info.serial_number}</code>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Key Usage */}
                        {(site.certificate_info.key_usage && site.certificate_info.key_usage.length > 0) && (
                          <div className="cert-subsection">
                            <div className="cert-subsection-title">Key Usage</div>
                            <div className="usage-tags">
                              {site.certificate_info.key_usage.map((usage, idx) => (
                                <span key={idx} className="usage-tag">{usage}</span>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Extended Key Usage */}
                        {(site.certificate_info.extended_key_usage && site.certificate_info.extended_key_usage.length > 0) && (
                          <div className="cert-subsection">
                            <div className="cert-subsection-title">Extended Key Usage</div>
                            <div className="usage-tags">
                              {site.certificate_info.extended_key_usage.map((usage, idx) => (
                                <span key={idx} className="usage-tag">{usage}</span>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Fingerprints */}
                        {(site.certificate_info.fingerprint_sha256 || site.certificate_info.fingerprint_sha1) && (
                          <div className="cert-subsection">
                            <div className="cert-subsection-title">Fingerprints</div>

                            {site.certificate_info.fingerprint_sha256 && (
                              <div className="detail-row">
                                <span className="detail-label">SHA-256:</span>
                                <code className="detail-value fingerprint">{site.certificate_info.fingerprint_sha256}</code>
                              </div>
                            )}

                            {site.certificate_info.fingerprint_sha1 && (
                              <div className="detail-row">
                                <span className="detail-label">SHA-1:</span>
                                <code className="detail-value fingerprint">{site.certificate_info.fingerprint_sha1}</code>
                              </div>
                            )}
                          </div>
                        )}

                        {/* OCSP & CRL */}
                        {((site.certificate_info.ocsp_responders && site.certificate_info.ocsp_responders.length > 0) ||
                          (site.certificate_info.crl_distribution && site.certificate_info.crl_distribution.length > 0)) && (
                          <div className="cert-subsection">
                            <div className="cert-subsection-title">Revocation Information</div>

                            {site.certificate_info.ocsp_responders && site.certificate_info.ocsp_responders.length > 0 && (
                              <div className="detail-row">
                                <span className="detail-label">OCSP:</span>
                                <code className="detail-value">{site.certificate_info.ocsp_responders[0]}</code>
                              </div>
                            )}

                            {site.certificate_info.crl_distribution && site.certificate_info.crl_distribution.length > 0 && (
                              <div className="detail-row">
                                <span className="detail-label">CRL:</span>
                                <code className="detail-value">{site.certificate_info.crl_distribution[0]}</code>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {site.root_directory && (
                  <div className="detail-section">
                    <h5>Application Path</h5>
                    <div className="detail-row">
                      <span className="detail-label">Root Directory:</span>
                      <code>{site.root_directory}</code>
                    </div>
                  </div>
                )}

                {site.running_application && (
                  <div className="detail-section running-app">
                    <h5>Nginx Listener (Port {site.running_application.port})</h5>
                    <div className="detail-row">
                      <span className="detail-label">Process:</span>
                      <span className="detail-value">{site.running_application.process_name}</span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">PID:</span>
                      <span className="detail-value">{site.running_application.pid}</span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">User:</span>
                      <span className="detail-value">{site.running_application.user}</span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">Protocol:</span>
                      <span className="detail-value">{site.running_application.protocol}</span>
                    </div>
                  </div>
                )}

                {site.proxy_passes && site.proxy_passes.length > 0 && (
                  <div className="detail-section proxy-apps">
                    <h5>Proxied Applications</h5>

                    {/* Show detected applications */}
                    {site.proxy_applications && site.proxy_applications.length > 0 && (
                      <div className="detected-apps">
                        <h6 className="subsection-title">Running Applications ({site.proxy_applications.length})</h6>
                        {site.proxy_applications.map((proxyApp, idx) => (
                          <div key={idx} className="proxy-app-item detected">
                            <div className="proxy-app-header">
                              <strong>{proxyApp.process_name}</strong>
                              <span className="proxy-badge success">Running</span>
                            </div>
                            <div className="proxy-app-details">
                              <div className="detail-row">
                                <span className="detail-label">Proxy URL:</span>
                                <code className="detail-value">{proxyApp.proxy_url}</code>
                              </div>
                              <div className="detail-row">
                                <span className="detail-label">Process:</span>
                                <span className="detail-value">{proxyApp.process_name}</span>
                              </div>
                              <div className="detail-row">
                                <span className="detail-label">PID:</span>
                                <span className="detail-value">{proxyApp.pid}</span>
                              </div>
                              <div className="detail-row">
                                <span className="detail-label">User:</span>
                                <span className="detail-value">{proxyApp.user}</span>
                              </div>
                              <div className="detail-row">
                                <span className="detail-label">Port:</span>
                                <span className="detail-value">{proxyApp.port}</span>
                              </div>
                              <div className="detail-row">
                                <span className="detail-label">Protocol:</span>
                                <span className="detail-value">{proxyApp.protocol}</span>
                              </div>
                              <div className="detail-row">
                                <span className="detail-label">Detection Method:</span>
                                <span className="detail-value detection-method">{proxyApp.detection_method}</span>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Show undetected proxy ports */}
                    {(() => {
                      // Extract ports from proxy_pass URLs that don't have detected apps
                      const detectedPorts = (site.proxy_applications || []).map(app => app.port);
                      const undetectedProxies = site.proxy_passes.filter(proxyUrl => {
                        const portMatch = proxyUrl.match(/:(\d+)/);
                        if (portMatch) {
                          const port = parseInt(portMatch[1]);
                          return !detectedPorts.includes(port);
                        }
                        return false;
                      });

                      if (undetectedProxies.length > 0) {
                        return (
                          <div className="undetected-apps">
                            <h6 className="subsection-title warning">Not Running ({undetectedProxies.length})</h6>
                            {undetectedProxies.map((proxyUrl, idx) => {
                              const portMatch = proxyUrl.match(/:(\d+)/);
                              const port = portMatch ? portMatch[1] : 'unknown';
                              return (
                                <div key={idx} className="proxy-app-item undetected">
                                  <div className="proxy-app-header">
                                    <strong>No process detected</strong>
                                    <span className="proxy-badge error">Not Running</span>
                                  </div>
                                  <div className="proxy-app-details">
                                    <div className="detail-row">
                                      <span className="detail-label">Proxy URL:</span>
                                      <code className="detail-value">{proxyUrl}</code>
                                    </div>
                                    <div className="detail-row">
                                      <span className="detail-label">Port:</span>
                                      <span className="detail-value">{port}</span>
                                    </div>
                                    <div className="detail-row">
                                      <span className="detail-label">Status:</span>
                                      <span className="detail-value warning-text">
                                        No application found on this port (tried: lsof, ss, netstat, fuser, /proc)
                                      </span>
                                    </div>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        );
                      }
                      return null;
                    })()}
                  </div>
                )}

                {site.proxy_passes && site.proxy_passes.length > 0 && (
                  <div className="detail-section">
                    <h5>Proxy Configurations</h5>
                    <div className="locations-list">
                      {site.proxy_passes.map((proxy, idx) => (
                        <code key={idx} className="location-item">{proxy}</code>
                      ))}
                    </div>
                  </div>
                )}

                {site.locations && site.locations.length > 0 && (
                  <div className="detail-section">
                    <h5>Location Blocks</h5>
                    <div className="locations-list">
                      {site.locations.map((location, idx) => (
                        <code key={idx} className="location-item">{location}</code>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default NginxSitesViewer;
