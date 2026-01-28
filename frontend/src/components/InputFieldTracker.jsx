import { useState } from 'react';
import FieldEncryptionSelector from './FieldEncryptionSelector';
import './InputFieldTracker.css';

function InputFieldTracker({ applicationId, fields }) {
  const [selectedField, setSelectedField] = useState(null);
  const [trackedFields, setTrackedFields] = useState(fields);

  // Update tracked fields when props change
  useState(() => {
    setTrackedFields(fields);
  }, [fields]);

  const handleConfigureField = (field) => {
    setSelectedField(field);
  };

  const handleCloseSelector = () => {
    setSelectedField(null);
  };

  const handleSaveEncryption = (updatedField) => {
    setTrackedFields(prevFields =>
      prevFields.map(field =>
        field.id === updatedField.id ? updatedField : field
      )
    );
    setSelectedField(null);
  };

  const totalFields = trackedFields.length;
  const encryptedFields = trackedFields.filter(f => f.encrypted).length;
  const quantumProofFields = trackedFields.filter(f =>
    f.encrypted && f.encryptionType?.toLowerCase().includes('kyber')
  ).length;
  const clientSideCount = trackedFields.filter(f => f.encryptionSide === 'client').length;

  if (trackedFields.length === 0) {
    return (
      <div className="input-field-tracker">
        <div className="tracker-header">
          <h2>📝 No Input Fields Detected</h2>
          <p className="tracker-subtitle">
            No input fields were discovered in your application yet.
            Make sure your application is properly configured with SSH access and the application path is correct.
            The system will automatically scan your Express/Node.js application to find form inputs, API endpoints, and data fields.
          </p>
          <div style={{marginTop: '20px', padding: '15px', background: '#f0f8ff', borderRadius: '8px', border: '1px solid #0066cc'}}>
            <strong>💡 Discovery Tips:</strong>
            <ul style={{marginTop: '10px', marginLeft: '20px'}}>
              <li>Ensure SSH connection is working properly</li>
              <li>Verify the application path points to your Express application root</li>
              <li>Discovery automatically finds: HTML form inputs, React components, API request bodies, and database operations</li>
              <li>Alternatively, create a <code>quantumguard.yaml</code> file in your application directory</li>
            </ul>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="input-field-tracker">
      <div className="tracker-header">
        <h2>📝 Input Field Tracking</h2>
        <p className="tracker-subtitle">
          Monitor encryption for all user input fields in your application
        </p>

        <div className="tracker-stats">
          <div className="stat-card">
            <div className="stat-number">{totalFields}</div>
            <div className="stat-label">Total Fields</div>
          </div>
          <div className="stat-card quantum">
            <div className="stat-number">{quantumProofFields}</div>
            <div className="stat-label">Quantum-Proof</div>
          </div>
          <div className="stat-card client">
            <div className="stat-number">{encryptedFields}</div>
            <div className="stat-label">Encrypted</div>
          </div>
          <div className="stat-card">
            <div className="stat-number">{clientSideCount}</div>
            <div className="stat-label">Client-Side</div>
          </div>
        </div>
      </div>

      <div className="fields-table">
        <table>
          <thead>
            <tr>
              <th>Field Name</th>
              <th>Type</th>
              <th>Source / Location</th>
              <th>Sensitivity</th>
              <th>Encryption</th>
              <th>Side</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {trackedFields.map(field => (
              <tr key={field.id}>
                <td>
                  <span className="field-name">{field.fieldName}</span>
                </td>
                <td>
                  <span className="field-type">{field.fieldType}</span>
                </td>
                <td>
                  <div style={{display: 'flex', flexDirection: 'column'}}>
                    <span className="page-path">{field.page}</span>
                    {field.source && (
                      <span style={{fontSize: '0.75em', color: '#666', marginTop: '2px'}}>
                        {field.source.split('/').pop()}
                      </span>
                    )}
                  </div>
                </td>
                <td>
                  {field.isSensitive && <span style={{background: '#ff4444', color: 'white', padding: '2px 8px', borderRadius: '12px', fontSize: '0.75em', marginRight: '4px'}}>🔴 Sensitive</span>}
                  {field.isPII && <span style={{background: '#ff9900', color: 'white', padding: '2px 8px', borderRadius: '12px', fontSize: '0.75em'}}>⚠️ PII</span>}
                  {!field.isSensitive && !field.isPII && <span style={{color: '#999'}}>—</span>}
                  {field.encryptionRecommended && !field.encrypted && (
                    <div style={{fontSize: '0.7em', color: '#0066cc', marginTop: '4px'}}>
                      ⚡ Encryption recommended
                    </div>
                  )}
                </td>
                <td>
                  <div className="encryption-info">
                    <span className="encryption-icon">
                      {field.encrypted ? '🔒' : '🔓'}
                    </span>
                    <span className="encryption-label">
                      {field.encrypted ? field.encryptionType : 'None'}
                    </span>
                  </div>
                </td>
                <td>
                  <span className={`side-badge ${field.encryptionSide}`}>
                    {field.encryptionSide === 'client' ? '💻 Client' : '🖥️ Server'}
                  </span>
                </td>
                <td>
                  <span className={`status-badge ${field.encrypted ? 'encrypted' : 'unencrypted'}`}>
                    {field.encrypted ? '✓ Encrypted' : '✗ Unencrypted'}
                  </span>
                </td>
                <td>
                  <button
                    onClick={() => handleConfigureField(field)}
                    className="configure-field-btn"
                  >
                    Configure
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="tracker-footer">
        <p className="footer-note">
          💡 Configure encryption for each field individually. Quantum-proof encryption (Kyber) provides
          protection against future quantum computing threats.
        </p>
      </div>

      {selectedField && (
        <FieldEncryptionSelector
          field={selectedField}
          onClose={handleCloseSelector}
          onSave={handleSaveEncryption}
        />
      )}
    </div>
  );
}

export default InputFieldTracker;
