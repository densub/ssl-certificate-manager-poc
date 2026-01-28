import { useState, useEffect } from 'react';
import EncryptionTopology from './EncryptionTopology';
import EncryptionSelector from './EncryptionSelector';
import CertificateConfigurator from './CertificateConfigurator';
import InputFieldTracker from './InputFieldTracker';
import OutputFieldTracker from './OutputFieldTracker';
import NginxSitesViewer from './NginxSitesViewer';
import axios from 'axios';
import './Dashboard.css';

function Dashboard({ application, onApplicationUpdate }) {
  const [activeTab, setActiveTab] = useState('topology');
  const [selectedLayer, setSelectedLayer] = useState(null);
  const [layers, setLayers] = useState([]);

  // Initialize layers from application data
  useEffect(() => {
    if (application) {
      const initialLayers = [
        {
          id: 'browser',
          name: 'Browser to Frontend',
          description: 'Client-side HTTPS connection to your web application',
          encryptionType: getEncryptionTypeFromStatus(application.layers?.browser),
          encryptionLabel: getEncryptionLabel(application.layers?.browser),
          keySize: '256-bit',
          protocol: getProtocolFromStatus(application.layers?.browser)
        },
        {
          id: 'frontend',
          name: 'Frontend to Backend',
          description: 'API communication between frontend and server',
          encryptionType: getEncryptionTypeFromStatus(application.layers?.frontend),
          encryptionLabel: getEncryptionLabel(application.layers?.frontend),
          keySize: '3072-bit equivalent',
          protocol: getProtocolFromStatus(application.layers?.frontend)
        },
        {
          id: 'backend',
          name: 'Backend to Database',
          description: 'Database connection encryption for data at rest',
          encryptionType: getEncryptionTypeFromStatus(application.layers?.backend),
          encryptionLabel: getEncryptionLabel(application.layers?.backend),
          keySize: '256-bit',
          protocol: getProtocolFromStatus(application.layers?.backend)
        }
      ];
      setLayers(initialLayers);
    }
  }, [application]);

  const getEncryptionTypeFromStatus = (status) => {
    if (status === 'quantum-proof') return 'kyber';
    if (status === 'secure') return 'tls13';
    if (status === 'standard') return 'tls12';
    return 'none';
  };

  const getEncryptionLabel = (status) => {
    if (status === 'quantum-proof') return 'Kyber (Post-Quantum)';
    if (status === 'secure') return 'TLS 1.3';
    if (status === 'standard') return 'TLS 1.2';
    return 'Not Configured';
  };

  const getProtocolFromStatus = (status) => {
    if (status === 'quantum-proof') return 'Kyber-768';
    if (status === 'secure') return 'TLS 1.3';
    if (status === 'standard') return 'TLS 1.2';
    return 'None';
  };

  const handleLayerClick = (layer) => {
    setSelectedLayer(layer);
  };

  const handleCloseSelector = () => {
    setSelectedLayer(null);
  };

  const handleSaveEncryption = async (updatedLayer) => {
    try {
      // If this is the browser layer, deploy certificate and update nginx config
      if (updatedLayer.id === 'browser' && updatedLayer.certificateConfig) {
        console.log('Deploying certificate with config:', updatedLayer.certificateConfig);

        const response = await axios.post('http://localhost:5001/api/certificates/deploy', {
          applicationId: application.id,
          certificateConfig: updatedLayer.certificateConfig,
          domain: application.url
        });

        if (response.data.success) {
          console.log('Certificate deployed successfully:', response.data);
          alert(`✅ Certificate deployed successfully!\n\n` +
                `Domain: ${response.data.details.domain}\n` +
                `Validation: ${response.data.details.validationLevel}\n` +
                `Coverage: ${response.data.details.coverage}\n` +
                `Algorithm: ${response.data.details.keyAlgorithm}\n` +
                `TLS Version: ${response.data.details.tlsVersion}\n` +
                `Cipher: ${response.data.details.cipherPreference}\n` +
                `Status: ${response.data.details.status}\n\n` +
                `Configuration saved and nginx updated!`);

          // Refresh application data to get updated certificate config
          if (onApplicationUpdate) {
            await onApplicationUpdate();
          }
        }
      }

      // Update local state
      setLayers(prevLayers =>
        prevLayers.map(layer =>
          layer.id === updatedLayer.id ? updatedLayer : layer
        )
      );
      setSelectedLayer(null);
    } catch (error) {
      console.error('Error deploying certificate:', error);
      alert('Failed to deploy certificate: ' + (error.response?.data?.error || error.message));
    }
  };

  if (!application) {
    return (
      <div className="dashboard">
        <div className="dashboard-content">
          <div className="loading-container">
            <div className="spinner"></div>
            <p>Loading application data...</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <div className="dashboard-tabs">
        <button
          className={`tab ${activeTab === 'topology' ? 'active' : ''}`}
          onClick={() => setActiveTab('topology')}
        >
          Encryption Layers
        </button>
        <button
          className={`tab ${activeTab === 'input' ? 'active' : ''}`}
          onClick={() => setActiveTab('input')}
        >
          Input Field Tracking
        </button>
        <button
          className={`tab ${activeTab === 'output' ? 'active' : ''}`}
          onClick={() => setActiveTab('output')}
        >
          Output Field Tracking
        </button>
        <button
          className={`tab ${activeTab === 'nginx' ? 'active' : ''}`}
          onClick={() => setActiveTab('nginx')}
        >
          Nginx Sites
        </button>
      </div>

      <div className="dashboard-content">
        {activeTab === 'topology' && (
          <div>
            <div className="dashboard-intro">
              <h3>🔮 Multi-Layer Quantum Encryption</h3>
              <p>
                Your application is protected by multiple layers of encryption. Click on any layer
                below to configure its encryption settings. Quantum-resistant encryption (Kyber)
                ensures your data remains secure even against future quantum computers.
              </p>
            </div>
            <EncryptionTopology
              layers={layers}
              onLayerClick={handleLayerClick}
            />
          </div>
        )}

        {activeTab === 'input' && (
          <div>
            <div className="dashboard-intro">
              <h3>📝 Input Field Encryption Tracking</h3>
              <p>
                Monitor and manage encryption for all user input fields in your application.
                Each field can be encrypted client-side or server-side with your choice of
                quantum-resistant algorithms.
              </p>
            </div>
            <InputFieldTracker
              applicationId={application.id}
              fields={application.fieldData?.inputFields || []}
            />
          </div>
        )}

        {activeTab === 'output' && (
          <div>
            <div className="dashboard-intro">
              <h3>📤 Output Field Encryption Tracking</h3>
              <p>
                Track encryption for data your application stores and sends. This includes
                database fields, generated files, and API responses. Ensure all sensitive
                data is encrypted before storage or transmission.
              </p>
            </div>
            <OutputFieldTracker
              applicationId={application.id}
              fields={application.fieldData?.outputFields || []}
            />
          </div>
        )}

        {activeTab === 'nginx' && (
          <div>
            <div className="dashboard-intro">
              <h3>🔧 Nginx Site Configurations</h3>
              <p>
                View all Nginx sites configured on your server. Each site shows its SSL/TLS
                configuration, certificate details, ports in use, and running applications
                detected via lsof. Changes to certificates will automatically update the
                corresponding site configuration.
              </p>
            </div>
            <NginxSitesViewer applicationId={application.id} />
          </div>
        )}
      </div>

      {selectedLayer && selectedLayer.id === 'browser' && (
        <CertificateConfigurator
          layer={selectedLayer}
          onClose={handleCloseSelector}
          onSave={handleSaveEncryption}
          applicationId={application?.id}
        />
      )}

      {selectedLayer && selectedLayer.id !== 'browser' && (
        <EncryptionSelector
          layer={selectedLayer}
          onClose={handleCloseSelector}
          onSave={handleSaveEncryption}
        />
      )}
    </div>
  );
}

export default Dashboard;
