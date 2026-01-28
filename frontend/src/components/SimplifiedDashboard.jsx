import { useState, useEffect } from 'react';
import NginxSitesViewer from './NginxSitesViewer';
import axios from 'axios';
import './SimplifiedDashboard.css';

function SimplifiedDashboard({ application, onApplicationUpdate }) {
  const [connectionStatus, setConnectionStatus] = useState(application?.connectionStatus || 'checking');
  const [serverInfo, setServerInfo] = useState(application?.server_info || {});
  const [isCheckingConnection, setIsCheckingConnection] = useState(false);

  // Periodically check connection status every 30 seconds
  useEffect(() => {
    // Initial check
    checkConnection();

    // Set up periodic checking
    const interval = setInterval(() => {
      checkConnection();
    }, 30000); // 30 seconds

    return () => clearInterval(interval);
  }, [application?.id]);

  const checkConnection = async () => {
    if (!application?.id) return;

    setIsCheckingConnection(true);
    try {
      const response = await axios.get(`http://localhost:5001/api/applications/${application.id}/connection-status`);
      setConnectionStatus(response.data.status);

      // Also refresh the application to get updated data
      if (onApplicationUpdate) {
        const appResponse = await axios.get(`http://localhost:5001/api/applications/${application.id}`);
        onApplicationUpdate(appResponse.data);
      }
    } catch (error) {
      console.error('Error checking connection:', error);
      setConnectionStatus('offline');
    } finally {
      setIsCheckingConnection(false);
    }
  };

  const handleRefresh = async () => {
    if (!application?.id) return;

    try {
      const response = await axios.post(`http://localhost:5001/api/applications/${application.id}/refresh`);
      if (onApplicationUpdate) {
        onApplicationUpdate(response.data);
      }
      checkConnection();
    } catch (error) {
      console.error('Error refreshing:', error);
    }
  };

  const getStatusBadge = () => {
    if (isCheckingConnection) {
      return <span className="status-badge status-checking">Checking...</span>;
    }

    switch (connectionStatus) {
      case 'online':
        return <span className="status-badge status-online">● Online</span>;
      case 'offline':
        return <span className="status-badge status-offline">● Offline</span>;
      default:
        return <span className="status-badge status-unknown">● Unknown</span>;
    }
  };

  return (
    <div className="simplified-dashboard">
      {/* Connection Status Header */}
      <div className="connection-header">
        <div className="server-info-section">
          <h2>{application?.name || 'Server'}</h2>
          <div className="server-details">
            <div className="detail-item">
              <span className="detail-label">Host:</span>
              <span className="detail-value">{application?.ssh?.host}</span>
            </div>
            {serverInfo.hostname && (
              <div className="detail-item">
                <span className="detail-label">Hostname:</span>
                <span className="detail-value">{serverInfo.hostname}</span>
              </div>
            )}
            {serverInfo.os && (
              <div className="detail-item">
                <span className="detail-label">OS:</span>
                <span className="detail-value">{serverInfo.os}</span>
              </div>
            )}
            {serverInfo.nginx_version && (
              <div className="detail-item">
                <span className="detail-label">Nginx:</span>
                <span className="detail-value">{serverInfo.nginx_version}</span>
              </div>
            )}
          </div>
        </div>

        <div className="status-section">
          <div className="status-display">
            {getStatusBadge()}
          </div>
          <div className="status-actions">
            <button
              onClick={checkConnection}
              className="btn-status-check"
              disabled={isCheckingConnection}
            >
              Check Connection
            </button>
            <button
              onClick={handleRefresh}
              className="btn-refresh"
            >
              Refresh Nginx Scan
            </button>
          </div>
          {application?.lastConnectionCheck && (
            <div className="last-check">
              Last checked: {new Date(application.lastConnectionCheck).toLocaleTimeString()}
            </div>
          )}
        </div>
      </div>

      {/* Nginx Sites Section */}
      <div className="nginx-section">
        <NginxSitesViewer applicationId={application?.id} />
      </div>
    </div>
  );
}

export default SimplifiedDashboard;
