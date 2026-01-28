import React, { useState } from 'react';
import './CreateApplication.css';
import api from '../services/api';

function SimplifiedCreateApplication({ onClose, onSuccess }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [formData, setFormData] = useState({
    name: '',
    sshHost: '',
    sshPort: '22',
    sshUsername: '',
    sshAuthMethod: 'password', // 'password' or 'key'
    sshPassword: '',
    sshPrivateKey: '',
  });

  const handleChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    setError(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    // Validation
    if (!formData.sshHost || !formData.sshUsername) {
      setError('Please fill in all required fields');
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

    setLoading(true);
    setError(null);

    try {
      const result = await api.createApplication(formData);
      onSuccess(result);
    } catch (err) {
      setError('Failed to connect to server: ' + (err.response?.data?.error || err.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="create-application-overlay">
      <div className="create-application-modal simplified">
        <div className="modal-header">
          <h2>Add New Server</h2>
          <button onClick={onClose} className="close-btn">×</button>
        </div>

        <div className="modal-description">
          <p>
            Connect to a server via SSH to automatically scan Nginx configuration
            and discover running applications on configured ports.
          </p>
        </div>

        {error && (
          <div className="error-banner">
            <span className="error-icon">⚠️</span>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="modal-content simplified-form">
          <div className="form-group">
            <label>
              Server Name <span className="optional">(optional)</span>
            </label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => handleChange('name', e.target.value)}
              placeholder="e.g., Production Server"
              className="form-input"
            />
            <small>Give this server a friendly name for easy identification</small>
          </div>

          <div className="form-row">
            <div className="form-group flex-3">
              <label>
                SSH Host <span className="required">*</span>
              </label>
              <input
                type="text"
                value={formData.sshHost}
                onChange={(e) => handleChange('sshHost', e.target.value)}
                placeholder="192.168.1.100 or server.example.com"
                className="form-input"
                required
              />
            </div>

            <div className="form-group flex-1">
              <label>
                Port <span className="required">*</span>
              </label>
              <input
                type="number"
                value={formData.sshPort}
                onChange={(e) => handleChange('sshPort', e.target.value)}
                placeholder="22"
                className="form-input"
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label>
              Username <span className="required">*</span>
            </label>
            <input
              type="text"
              value={formData.sshUsername}
              onChange={(e) => handleChange('sshUsername', e.target.value)}
              placeholder="root or ubuntu"
              className="form-input"
              required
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
              <label>
                SSH Password <span className="required">*</span>
              </label>
              <input
                type="password"
                value={formData.sshPassword}
                onChange={(e) => handleChange('sshPassword', e.target.value)}
                placeholder="Enter SSH password"
                className="form-input"
                required
              />
            </div>
          ) : (
            <div className="form-group">
              <label>
                SSH Private Key <span className="required">*</span>
              </label>
              <textarea
                value={formData.sshPrivateKey}
                onChange={(e) => handleChange('sshPrivateKey', e.target.value)}
                placeholder="-----BEGIN OPENSSH PRIVATE KEY-----&#10;...&#10;-----END OPENSSH PRIVATE KEY-----"
                className="form-textarea"
                rows="8"
                required
              />
              <small>Paste your private key (including BEGIN and END lines)</small>
            </div>
          )}

          <div className="modal-actions">
            <button
              type="button"
              onClick={onClose}
              className="btn btn-secondary"
              disabled={loading}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
            >
              {loading ? (
                <>
                  <span className="spinner-small"></span>
                  Connecting...
                </>
              ) : (
                'Connect & Scan'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default SimplifiedCreateApplication;
