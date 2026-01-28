import { useState, useEffect } from 'react';
import './App.css';
// COMMENTED OUT - Old complex dashboard
// import Dashboard from './components/Dashboard';
import SimplifiedDashboard from './components/SimplifiedDashboard';
import ApplicationList from './components/ApplicationList';
// COMMENTED OUT - Old complex create form
// import CreateApplication from './components/CreateApplication';
import SimplifiedCreateApplication from './components/SimplifiedCreateApplication';
import { certificateService } from './services/api';
import api from './services/api';

function App() {
  const [isBackendHealthy, setIsBackendHealthy] = useState(false);
  const [isChecking, setIsChecking] = useState(true);
  const [currentView, setCurrentView] = useState('applications'); // 'applications', 'dashboard', 'create'
  const [selectedApplication, setSelectedApplication] = useState(null);

  useEffect(() => {
    checkBackendHealth();
  }, []);

  const checkBackendHealth = async () => {
    try {
      await certificateService.healthCheck();
      setIsBackendHealthy(true);
    } catch (error) {
      setIsBackendHealthy(false);
      console.error('Backend health check failed:', error);
    } finally {
      setIsChecking(false);
    }
  };

  const handleSelectApplication = (app) => {
    setSelectedApplication(app);
    setCurrentView('dashboard');
  };

  const refreshApplicationData = async () => {
    if (selectedApplication) {
      try {
        const response = await api.getApplication(selectedApplication.id);
        if (response.success) {
          setSelectedApplication(response.application);
          console.log('Application data refreshed:', response.application);
        }
      } catch (error) {
        console.error('Failed to refresh application data:', error);
      }
    }
  };

  const handleCreateNew = () => {
    setCurrentView('create');
  };

  const handleCloseCreate = () => {
    setCurrentView('applications');
  };

  const handleCreateSuccess = (newApp) => {
    setCurrentView('applications');
    alert(`Application "${newApp.name}" created successfully!`);
  };

  const handleBackToApplications = () => {
    setSelectedApplication(null);
    setCurrentView('applications');
  };

  if (isChecking) {
    return (
      <div className="app">
        <div className="loading-container">
          <div className="spinner"></div>
          <p>Connecting to backend...</p>
        </div>
      </div>
    );
  }

  if (!isBackendHealthy) {
    return (
      <div className="app">
        <div className="error-container">
          <h2>Backend Connection Error</h2>
          <p>Unable to connect to the backend API.</p>
          <p>Please ensure the Flask backend is running on port 5001.</p>
          <button onClick={checkBackendHealth} className="btn btn-primary">
            Retry Connection
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      {/* Header - show different content based on view */}
      {currentView === 'dashboard' ? (
        <header className="app-header app-header-compact">
          <div className="container">
            <div className="header-content header-with-back">
              <button onClick={handleBackToApplications} className="back-button">
                ← Back to Applications
              </button>
              <div className="app-title-section">
                <h1>
                  <span className="app-icon">{selectedApplication?.icon || '🚀'}</span>
                  {selectedApplication?.name || 'Application'}
                </h1>
                <p className="tagline">{selectedApplication?.url}</p>
              </div>
            </div>
          </div>
        </header>
      ) : (
        <header className="app-header">
          <div className="container">
            <div className="header-content">
              <h1>🔧 Nginx Configuration Manager</h1>
              <p className="tagline">SSH-based Nginx Site Scanner & Application Monitor</p>
            </div>
          </div>
        </header>
      )}

      <main className="app-main">
        <div className="container">
          {currentView === 'applications' && (
            <ApplicationList
              onSelectApplication={handleSelectApplication}
              onCreateNew={handleCreateNew}
            />
          )}

          {currentView === 'dashboard' && selectedApplication && (
            <SimplifiedDashboard
              application={selectedApplication}
              onApplicationUpdate={setSelectedApplication}
            />
          )}

          {currentView === 'create' && (
            <SimplifiedCreateApplication
              onClose={handleCloseCreate}
              onSuccess={handleCreateSuccess}
            />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
