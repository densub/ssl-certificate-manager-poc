import axios from 'axios';

const API_BASE_URL = 'http://localhost:5001/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const certificateService = {
  // Get all certificates
  getAllCertificates: async () => {
    const response = await api.get('/certificates');
    return response.data;
  },

  // Upload a new certificate
  uploadCertificate: async (certificateFile, privateKeyFile) => {
    const formData = new FormData();
    formData.append('certificate', certificateFile);
    if (privateKeyFile) {
      formData.append('private_key', privateKeyFile);
    }

    const response = await api.post('/certificates/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  // Analyze a specific certificate
  analyzeCertificate: async (filename) => {
    const response = await api.get(`/certificates/${filename}/analyze`);
    return response.data;
  },

  // Switch certificate
  switchCertificate: async (certificate, privateKey, serverType, domain) => {
    const response = await api.post('/certificates/switch', {
      certificate,
      private_key: privateKey,
      server_type: serverType,
      domain,
    });
    return response.data;
  },

  // Get supported servers
  getSupportedServers: async () => {
    const response = await api.get('/servers/supported');
    return response.data;
  },

  // Health check
  healthCheck: async () => {
    const response = await api.get('/health');
    return response.data;
  },
};

// Application Management API
api.getApplications = async () => {
  const response = await api.get('/applications');
  return response.data;
};

api.getApplication = async (appId) => {
  const response = await api.get(`/applications/${appId}`);
  return response.data;
};

api.createApplication = async (applicationData) => {
  const response = await api.post('/applications/create', applicationData);
  return response.data;
};

api.deleteApplication = async (appId) => {
  const response = await api.delete(`/applications/${appId}`);
  return response.data;
};

api.refreshApplication = async (appId) => {
  const response = await api.post(`/applications/${appId}/refresh`);
  return response.data;
};

// Field Discovery and Encryption API
api.discoverFields = async (applicationId, source, config) => {
  const response = await api.post('/fields/discover', {
    application_id: applicationId,
    source,
    config
  });
  return response.data;
};

api.getDiscoveredFields = async (applicationId, configured = null) => {
  let url = `/fields/discovered?application_id=${applicationId}`;
  if (configured !== null) {
    url += `&configured=${configured}`;
  }
  const response = await api.get(url);
  return response.data;
};

api.getConfiguredFields = async (applicationId) => {
  const response = await api.get(`/fields/config/application/${applicationId}`);
  return response.data;
};

api.configureField = async (fieldConfig) => {
  const response = await api.post('/fields/config', fieldConfig);
  return response.data;
};

api.updateFieldEncryption = async (fieldId, encryptionType, encryptionMethod) => {
  const response = await api.put(`/fields/config/${fieldId}`, {
    encryption_type: encryptionType,
    encryption_method: encryptionMethod
  });
  return response.data;
};

api.deleteFieldConfig = async (fieldId) => {
  const response = await api.delete(`/fields/config/${fieldId}`);
  return response.data;
};

api.bulkConfigureFields = async (applicationId, configurations) => {
  const response = await api.post('/fields/bulk-configure', {
    application_id: applicationId,
    configurations
  });
  return response.data;
};

api.encryptPayload = async (applicationId, payload) => {
  const response = await api.post('/fields/encrypt', {
    application_id: applicationId,
    payload
  });
  return response.data;
};

api.decryptPayload = async (applicationId, encryptedPayload) => {
  const response = await api.post('/fields/decrypt', {
    application_id: applicationId,
    encrypted_payload: encryptedPayload
  });
  return response.data;
};

api.getEncryptionMethods = async () => {
  const response = await api.get('/fields/methods');
  return response.data;
};

export default api;
