import { useState } from 'react';
import { certificateService } from '../services/api';
import './CertificateUpload.css';

function CertificateUpload({ onUploadSuccess }) {
  const [certificateFile, setCertificateFile] = useState(null);
  const [privateKeyFile, setPrivateKeyFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [analysis, setAnalysis] = useState(null);

  const handleCertificateChange = (e) => {
    setCertificateFile(e.target.files[0]);
    setError(null);
    setSuccess(null);
    setAnalysis(null);
  };

  const handlePrivateKeyChange = (e) => {
    setPrivateKeyFile(e.target.files[0]);
    setError(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!certificateFile) {
      setError('Please select a certificate file');
      return;
    }

    try {
      setUploading(true);
      setError(null);
      setSuccess(null);
      setAnalysis(null);

      const result = await certificateService.uploadCertificate(
        certificateFile,
        privateKeyFile
      );

      setSuccess('Certificate uploaded successfully!');
      setAnalysis(result.analysis);

      // Clear form
      setCertificateFile(null);
      setPrivateKeyFile(null);
      e.target.reset();

      // Notify parent
      if (onUploadSuccess) {
        setTimeout(() => {
          onUploadSuccess();
        }, 2000);
      }
    } catch (err) {
      setError('Failed to upload certificate: ' + (err.response?.data?.error || err.message));
      console.error('Upload error:', err);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="certificate-upload">
      <h2>Upload New SSL Certificate</h2>
      <p className="description">
        Upload your SSL certificate and private key files. The certificate will be automatically
        analyzed for security issues and recommendations.
      </p>

      <form onSubmit={handleSubmit} className="upload-form">
        <div className="form-group">
          <label htmlFor="certificate">
            Certificate File <span className="required">*</span>
          </label>
          <input
            type="file"
            id="certificate"
            accept=".pem,.crt,.cer"
            onChange={handleCertificateChange}
            disabled={uploading}
            className="file-input"
          />
          <p className="help-text">Accepted formats: .pem, .crt, .cer</p>
          {certificateFile && (
            <p className="selected-file">Selected: {certificateFile.name}</p>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="privateKey">Private Key File (Optional)</label>
          <input
            type="file"
            id="privateKey"
            accept=".pem,.key"
            onChange={handlePrivateKeyChange}
            disabled={uploading}
            className="file-input"
          />
          <p className="help-text">Required for certificate switching. Formats: .pem, .key</p>
          {privateKeyFile && (
            <p className="selected-file">Selected: {privateKeyFile.name}</p>
          )}
        </div>

        {error && <div className="error-message">{error}</div>}
        {success && <div className="success-message">{success}</div>}

        {analysis && (
          <div className="analysis-preview">
            <h3>Certificate Analysis</h3>
            <div className="analysis-summary">
              <div className="analysis-item">
                <span className="label">Subject:</span>
                <span className="value">{analysis.subject}</span>
              </div>
              <div className="analysis-item">
                <span className="label">Issuer:</span>
                <span className="value">{analysis.issuer}</span>
              </div>
              <div className="analysis-item">
                <span className="label">Security Score:</span>
                <span className={`value score-${analysis.security_score >= 80 ? 'good' : analysis.security_score >= 60 ? 'fair' : 'poor'}`}>
                  {analysis.security_score}/100
                </span>
              </div>
              <div className="analysis-item">
                <span className="label">Status:</span>
                <span className={`value status-${analysis.status}`}>
                  {analysis.status}
                </span>
              </div>
            </div>
            {analysis.issues && analysis.issues.length > 0 && (
              <div className="issues-preview">
                <strong>Issues found:</strong>
                <ul>
                  {analysis.issues.map((issue, idx) => (
                    <li key={idx}>{issue}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        <div className="form-actions">
          <button
            type="submit"
            disabled={uploading || !certificateFile}
            className="btn btn-primary"
          >
            {uploading ? 'Uploading...' : 'Upload Certificate'}
          </button>
        </div>
      </form>
    </div>
  );
}

export default CertificateUpload;
