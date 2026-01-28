import React, { useState } from 'react';
import './CreateApplication.css';
import api from '../services/api';

function CreateApplication({ onClose, onSuccess }) {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [formData, setFormData] = useState({
    // Step 1: Basic Information
    name: '',
    url: '',
    description: '',
    icon: '🚀',

    // Step 2: SSH Connection
    sshHost: '',
    sshPort: '22',
    sshUsername: '',
    sshAuthMethod: 'password', // 'password' or 'key'
    sshPassword: '',
    sshPrivateKey: '',

    // Step 3: Application Details
    appPath: '',
    webServer: 'nginx', // 'nginx' or 'apache'
    framework: 'react', // 'react', 'vue', 'angular', 'flask', 'express', 'django'

    // Discovery settings
    autoDiscoverFields: true,
    discoverySource: 'api_endpoint', // 'api_endpoint', 'database_schema', 'runtime_payload'
    apiEndpoint: '',
    databaseType: 'postgresql',
    databaseConnection: '',
  });

  const handleChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    setError(null);
  };

  const handleNext = () => {
    // Validation
    if (step === 1) {
      if (!formData.name || !formData.url) {
        setError('Please fill in all required fields');
        return;
      }
    } else if (step === 2) {
      if (!formData.sshHost || !formData.sshUsername) {
        setError('Please fill in SSH connection details');
        return;
      }
      if (formData.sshAuthMethod === 'password' && !formData.sshPassword) {
        setError('Please provide SSH password');
        return;
      }
      if (formData.sshAuthMethod === 'key' && !formData.sshPrivateKey) {
        setError('Please provide SSH private key');
        return;
      }
    }

    setError(null);
    setStep(step + 1);
  };

  const handleBack = () => {
    setError(null);
    setStep(step - 1);
  };

  const handleSubmit = async () => {
    if (!formData.appPath) {
      setError('Please specify the application path on the server');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const result = await api.createApplication(formData);
      onSuccess(result);
    } catch (err) {
      setError('Failed to create application: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const iconOptions = ['🚀', '💻', '🌐', '📱', '⚡', '🔒', '🎯', '🛡️', '💼', '🏢'];

  return (
    <div className="create-application-overlay">
      <div className="create-application-modal">
        <div className="modal-header">
          <h2>Create New Application</h2>
          <button onClick={onClose} className="close-btn">×</button>
        </div>

        <div className="progress-steps">
          <div className={`step ${step >= 1 ? 'active' : ''} ${step > 1 ? 'completed' : ''}`}>
            <div className="step-number">1</div>
            <div className="step-label">Basic Info</div>
          </div>
          <div className="step-line"></div>
          <div className={`step ${step >= 2 ? 'active' : ''} ${step > 2 ? 'completed' : ''}`}>
            <div className="step-number">2</div>
            <div className="step-label">SSH Connection</div>
          </div>
          <div className="step-line"></div>
          <div className={`step ${step >= 3 ? 'active' : ''}`}>
            <div className="step-number">3</div>
            <div className="step-label">App Details</div>
          </div>
        </div>

        {error && (
          <div className="error-banner">
            <span className="error-icon">⚠️</span>
            {error}
          </div>
        )}

        <div className="modal-content">
          {/* Step 1: Basic Information */}
          {step === 1 && (
            <div className="form-step">
              <h3>Basic Information</h3>
              <p className="step-description">
                Provide basic details about your application
              </p>

              <div className="form-group">
                <label>Application Icon</label>
                <div className="icon-selector">
                  {iconOptions.map(icon => (
                    <button
                      key={icon}
                      className={`icon-option ${formData.icon === icon ? 'selected' : ''}`}
                      onClick={() => handleChange('icon', icon)}
                    >
                      {icon}
                    </button>
                  ))}
                </div>
              </div>

              <div className="form-group">
                <label>Application Name *</label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => handleChange('name', e.target.value)}
                  placeholder="e.g., My E-commerce App"
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label>Application URL *</label>
                <input
                  type="url"
                  value={formData.url}
                  onChange={(e) => handleChange('url', e.target.value)}
                  placeholder="https://myapp.com"
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label>Description (Optional)</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => handleChange('description', e.target.value)}
                  placeholder="Brief description of your application..."
                  className="form-textarea"
                  rows="3"
                />
              </div>
            </div>
          )}

          {/* Step 2: SSH Connection */}
          {step === 2 && (
            <div className="form-step">
              <h3>SSH Connection Details</h3>
              <p className="step-description">
                QuantumGuard needs SSH access to scan your server and discover encryption configuration
              </p>

              <div className="form-row">
                <div className="form-group">
                  <label>SSH Host *</label>
                  <input
                    type="text"
                    value={formData.sshHost}
                    onChange={(e) => handleChange('sshHost', e.target.value)}
                    placeholder="192.168.1.100 or example.com"
                    className="form-input"
                  />
                </div>

                <div className="form-group">
                  <label>SSH Port</label>
                  <input
                    type="number"
                    value={formData.sshPort}
                    onChange={(e) => handleChange('sshPort', e.target.value)}
                    placeholder="22"
                    className="form-input"
                  />
                </div>
              </div>

              <div className="form-group">
                <label>SSH Username *</label>
                <input
                  type="text"
                  value={formData.sshUsername}
                  onChange={(e) => handleChange('sshUsername', e.target.value)}
                  placeholder="ubuntu, root, deploy, etc."
                  className="form-input"
                />
              </div>

              <div className="form-group">
                <label>Authentication Method</label>
                <div className="radio-group">
                  <label className="radio-option">
                    <input
                      type="radio"
                      value="password"
                      checked={formData.sshAuthMethod === 'password'}
                      onChange={(e) => handleChange('sshAuthMethod', e.target.value)}
                    />
                    <span>Password</span>
                  </label>
                  <label className="radio-option">
                    <input
                      type="radio"
                      value="key"
                      checked={formData.sshAuthMethod === 'key'}
                      onChange={(e) => handleChange('sshAuthMethod', e.target.value)}
                    />
                    <span>Private Key</span>
                  </label>
                </div>
              </div>

              {formData.sshAuthMethod === 'password' ? (
                <div className="form-group">
                  <label>SSH Password *</label>
                  <input
                    type="password"
                    value={formData.sshPassword}
                    onChange={(e) => handleChange('sshPassword', e.target.value)}
                    placeholder="Enter SSH password"
                    className="form-input"
                  />
                </div>
              ) : (
                <div className="form-group">
                  <label>SSH Private Key *</label>
                  <textarea
                    value={formData.sshPrivateKey}
                    onChange={(e) => handleChange('sshPrivateKey', e.target.value)}
                    placeholder="-----BEGIN RSA PRIVATE KEY-----&#10;...&#10;-----END RSA PRIVATE KEY-----"
                    className="form-textarea"
                    rows="6"
                  />
                  <span className="form-hint">
                    Paste your SSH private key here (RSA, ED25519, etc.)
                  </span>
                </div>
              )}

              <div className="security-note">
                <span className="note-icon">🔒</span>
                <div>
                  <strong>Security Note:</strong> SSH credentials are encrypted and stored securely.
                  They are only used to connect to your server for configuration discovery.
                </div>
              </div>
            </div>
          )}

          {/* Step 3: Application Details */}
          {step === 3 && (
            <div className="form-step">
              <h3>Application Configuration & Field Discovery</h3>
              <p className="step-description">
                Configure your application and set up automatic field discovery
              </p>

              <div className="form-group">
                <label>Application Path on Server *</label>
                <input
                  type="text"
                  value={formData.appPath}
                  onChange={(e) => handleChange('appPath', e.target.value)}
                  placeholder="/var/www/myapp or /home/user/applications/myapp"
                  className="form-input"
                />
                <span className="form-hint">
                  Absolute path to your application directory on the server
                </span>
              </div>

              <div className="form-group">
                <label>Web Server</label>
                <select
                  value={formData.webServer}
                  onChange={(e) => handleChange('webServer', e.target.value)}
                  className="form-select"
                >
                  <option value="nginx">Nginx</option>
                  <option value="apache">Apache</option>
                  <option value="other">Other / Unknown</option>
                </select>
                <span className="form-hint">
                  QuantumGuard will scan this web server's SSL/TLS configuration
                </span>
              </div>

              <div className="form-group">
                <label>Application Framework</label>
                <select
                  value={formData.framework}
                  onChange={(e) => handleChange('framework', e.target.value)}
                  className="form-select"
                >
                  <optgroup label="Frontend">
                    <option value="react">React</option>
                    <option value="vue">Vue.js</option>
                    <option value="angular">Angular</option>
                    <option value="html">HTML/JavaScript</option>
                  </optgroup>
                  <optgroup label="Backend">
                    <option value="express">Express.js (Node)</option>
                    <option value="flask">Flask (Python)</option>
                    <option value="django">Django (Python)</option>
                    <option value="spring">Spring Boot (Java)</option>
                  </optgroup>
                </select>
              </div>

              <div className="form-group">
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={formData.autoDiscoverFields}
                    onChange={(e) => handleChange('autoDiscoverFields', e.target.checked)}
                  />
                  <span>Enable automatic field discovery after creation</span>
                </label>
                <span className="form-hint">
                  Recommended: Automatically discover and suggest fields for encryption
                </span>
              </div>

              {formData.autoDiscoverFields && (
                <div className="discovery-options">
                  <div className="form-group">
                    <label>Discovery Method</label>
                    <select
                      value={formData.discoverySource}
                      onChange={(e) => handleChange('discoverySource', e.target.value)}
                      className="form-select"
                    >
                      <option value="runtime_payload">Runtime Request/Response Payloads</option>
                      <option value="api_endpoint">API Endpoints (OpenAPI/Swagger)</option>
                      <option value="database_schema">Database Schema</option>
                    </select>
                  </div>

                  {formData.discoverySource === 'api_endpoint' && (
                    <div className="form-group">
                      <label>OpenAPI/Swagger URL (Optional)</label>
                      <input
                        type="url"
                        value={formData.apiEndpoint}
                        onChange={(e) => handleChange('apiEndpoint', e.target.value)}
                        placeholder="https://api.myapp.com/openapi.json"
                        className="form-input"
                      />
                      <span className="form-hint">
                        Leave blank to discover later via dashboard
                      </span>
                    </div>
                  )}

                  {formData.discoverySource === 'database_schema' && (
                    <>
                      <div className="form-group">
                        <label>Database Type</label>
                        <select
                          value={formData.databaseType}
                          onChange={(e) => handleChange('databaseType', e.target.value)}
                          className="form-select"
                        >
                          <option value="postgresql">PostgreSQL</option>
                          <option value="mongodb">MongoDB</option>
                          <option value="mysql">MySQL</option>
                        </select>
                      </div>
                      <div className="form-group">
                        <label>Database Connection String (Optional)</label>
                        <input
                          type="text"
                          value={formData.databaseConnection}
                          onChange={(e) => handleChange('databaseConnection', e.target.value)}
                          placeholder="postgresql://user:pass@localhost:5432/mydb"
                          className="form-input"
                        />
                        <span className="form-hint">
                          Leave blank to configure later via dashboard
                        </span>
                      </div>
                    </>
                  )}
                </div>
              )}

              <div className="info-box">
                <h4>🔍 What happens next?</h4>
                <ol>
                  <li>QuantumGuard connects to your server via SSH</li>
                  <li>Scans web server configuration (SSL/TLS certificates & settings)</li>
                  <li>Creates application profile in the database</li>
                  {formData.autoDiscoverFields && (
                    <>
                      <li><strong>Discovers fields</strong> from your application automatically</li>
                      <li><strong>Detects sensitive data</strong> (passwords, PII, credit cards)</li>
                      <li>Suggests encryption configurations based on field types</li>
                    </>
                  )}
                  <li>Populates the dashboard with all discovered data</li>
                </ol>
                <p><strong>No configuration files needed!</strong> Everything is discovered and stored automatically.</p>
              </div>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button
            onClick={onClose}
            className="btn btn-secondary"
            disabled={loading}
          >
            Cancel
          </button>

          {step > 1 && (
            <button
              onClick={handleBack}
              className="btn btn-secondary"
              disabled={loading}
            >
              ← Back
            </button>
          )}

          {step < 3 ? (
            <button
              onClick={handleNext}
              className="btn btn-primary"
            >
              Next →
            </button>
          ) : (
            <button
              onClick={handleSubmit}
              className="btn btn-primary"
              disabled={loading}
            >
              {loading ? (
                <>
                  <span className="spinner-sm"></span>
                  Creating & Scanning...
                </>
              ) : (
                'Create Application'
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export default CreateApplication;
