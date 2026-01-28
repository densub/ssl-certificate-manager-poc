import React, { useState, useEffect } from 'react';
import './ApplicationList.css';
import api from '../services/api';

function ApplicationList({ onSelectApplication, onCreateNew }) {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadApplications();
  }, []);

  const loadApplications = async () => {
    try {
      setLoading(true);
      const apps = await api.getApplications();
      setApplications(apps);
      setError(null);
    } catch (err) {
      setError('Failed to load applications: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (appId, appName) => {
    if (!window.confirm(`Are you sure you want to delete "${appName}"?`)) {
      return;
    }

    try {
      await api.deleteApplication(appId);
      setApplications(applications.filter(app => app.id !== appId));
    } catch (err) {
      alert('Failed to delete application: ' + err.message);
    }
  };

  const handleRefresh = async (appId) => {
    try {
      await api.refreshApplication(appId);
      alert('Application refresh started. This may take a few moments...');
      // Reload after refresh
      setTimeout(() => loadApplications(), 3000);
    } catch (err) {
      alert('Failed to refresh application: ' + err.message);
    }
  };

  if (loading) {
    return (
      <div className="application-list-loading">
        <div className="spinner"></div>
        <p>Loading applications...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="application-list-error">
        <h2>Error</h2>
        <p>{error}</p>
        <button onClick={loadApplications} className="btn btn-primary">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="application-list">
      <div className="application-list-header">
        <div>
          <h1>🔮 Your Applications</h1>
          <p className="subtitle">Manage quantum-ready encryption for all your applications</p>
        </div>
        <button onClick={onCreateNew} className="btn btn-primary">
          + Create New Application
        </button>
      </div>

      {applications.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">📱</div>
          <h2>No Applications Yet</h2>
          <p>Get started by creating your first application</p>
          <button onClick={onCreateNew} className="btn btn-primary">
            Create Your First Application
          </button>
        </div>
      ) : (
        <div className="applications-grid">
          {applications.map(app => (
            <div key={app.id} className="application-card">
              <div className="app-card-header">
                <div className="app-icon">{app.icon || '🚀'}</div>
                <div className="app-info">
                  <h3>{app.name}</h3>
                  <p className="app-url">{app.url}</p>
                </div>
              </div>

              <div className="app-stats">
                <div className="stat">
                  <span className="stat-label">Status</span>
                  <span className={`status-badge ${app.status}`}>
                    {app.status === 'active' ? '✓ Active' :
                     app.status === 'scanning' ? '⟳ Scanning' :
                     app.status === 'error' ? '✗ Error' : '○ Inactive'}
                  </span>
                </div>
                <div className="stat">
                  <span className="stat-label">Server</span>
                  <span className="stat-value">{app.server || 'N/A'}</span>
                </div>
                <div className="stat">
                  <span className="stat-label">Web Server</span>
                  <span className="stat-value">{app.webServer || 'Unknown'}</span>
                </div>
              </div>

              <div className="app-metrics">
                <div className="metric">
                  <div className="metric-value">{app.inputFields || 0}</div>
                  <div className="metric-label">Input Fields</div>
                </div>
                <div className="metric">
                  <div className="metric-value">{app.outputFields || 0}</div>
                  <div className="metric-label">Output Fields</div>
                </div>
                <div className="metric">
                  <div className="metric-value">{app.encryptedFields || 0}</div>
                  <div className="metric-label">Encrypted</div>
                </div>
                <div className="metric">
                  <div className="metric-value">{app.quantumProof || 0}</div>
                  <div className="metric-label">Quantum-Proof</div>
                </div>
              </div>

              <div className="app-encryption-layers">
                <div className="layer-label">Encryption Layers:</div>
                <div className="layers">
                  <span className={`layer-badge ${app.layers?.browser || 'inactive'}`}>
                    Browser
                  </span>
                  <span className={`layer-badge ${app.layers?.frontend || 'inactive'}`}>
                    Frontend
                  </span>
                  <span className={`layer-badge ${app.layers?.backend || 'inactive'}`}>
                    Backend
                  </span>
                </div>
              </div>

              <div className="app-meta">
                <span className="last-updated">
                  Last updated: {app.lastUpdated ? new Date(app.lastUpdated).toLocaleString() : 'Never'}
                </span>
              </div>

              <div className="app-actions">
                <button
                  onClick={() => onSelectApplication(app)}
                  className="btn btn-primary btn-sm"
                >
                  Open Dashboard
                </button>
                <button
                  onClick={() => handleRefresh(app.id)}
                  className="btn btn-secondary btn-sm"
                  title="Refresh from server"
                >
                  ⟳ Refresh
                </button>
                <button
                  onClick={() => handleDelete(app.id, app.name)}
                  className="btn btn-danger btn-sm"
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default ApplicationList;
