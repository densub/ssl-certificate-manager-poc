/**
 * Encryption Interceptor for Axios
 * Automatically encrypts/decrypts request/response payloads based on field configurations
 */

import api from './api';

class EncryptionInterceptor {
  constructor() {
    this.enabled = false;
    this.applicationId = null;
    this.fieldConfigs = new Map();
    this.requestInterceptor = null;
    this.responseInterceptor = null;
  }

  /**
   * Enable encryption interceptor for an application
   */
  async enable(applicationId) {
    this.applicationId = applicationId;
    this.enabled = true;

    // Fetch field configurations
    await this.loadFieldConfigurations();

    // Setup request interceptor (encrypt outgoing data)
    this.requestInterceptor = api.interceptors.request.use(
      async (config) => {
        if (!this.enabled || !this.shouldIntercept(config)) {
          return config;
        }

        try {
          // Encrypt request body
          if (config.data) {
            const encrypted = await this.encryptPayload(config.data);
            config.data = encrypted;

            // Add encryption metadata header
            config.headers['X-Encryption-Enabled'] = 'true';
            config.headers['X-Application-Id'] = this.applicationId;
          }
        } catch (error) {
          console.error('Request encryption error:', error);
          // Continue without encryption on error
        }

        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Setup response interceptor (decrypt incoming data)
    this.responseInterceptor = api.interceptors.response.use(
      async (response) => {
        if (!this.enabled || !this.shouldIntercept(response.config)) {
          return response;
        }

        try {
          // Check if response was encrypted
          const isEncrypted = response.headers['x-encryption-enabled'] === 'true';

          if (isEncrypted && response.data) {
            const decrypted = await this.decryptPayload(response.data);
            response.data = decrypted;
          }
        } catch (error) {
          console.error('Response decryption error:', error);
          // Return original response on error
        }

        return response;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    console.log(`Encryption interceptor enabled for application: ${applicationId}`);
  }

  /**
   * Disable encryption interceptor
   */
  disable() {
    if (this.requestInterceptor !== null) {
      api.interceptors.request.eject(this.requestInterceptor);
      this.requestInterceptor = null;
    }

    if (this.responseInterceptor !== null) {
      api.interceptors.response.eject(this.responseInterceptor);
      this.responseInterceptor = null;
    }

    this.enabled = false;
    this.applicationId = null;
    this.fieldConfigs.clear();

    console.log('Encryption interceptor disabled');
  }

  /**
   * Load field configurations from backend
   */
  async loadFieldConfigurations() {
    try {
      const response = await api.getConfiguredFields(this.applicationId);
      const fields = response.fields || [];

      this.fieldConfigs.clear();
      fields.forEach(field => {
        this.fieldConfigs.set(field.field_name, field);
      });

      console.log(`Loaded ${fields.length} field configurations`);
    } catch (error) {
      console.error('Error loading field configurations:', error);
    }
  }

  /**
   * Refresh field configurations
   */
  async refresh() {
    if (this.applicationId) {
      await this.loadFieldConfigurations();
    }
  }

  /**
   * Check if request should be intercepted
   */
  shouldIntercept(config) {
    // Don't intercept field discovery/configuration endpoints
    if (config.url?.includes('/fields/')) {
      return false;
    }

    // Don't intercept health checks
    if (config.url?.includes('/health')) {
      return false;
    }

    return true;
  }

  /**
   * Encrypt payload using backend encryption engine
   */
  async encryptPayload(payload) {
    if (!this.applicationId) {
      return payload;
    }

    try {
      // Use backend encryption endpoint
      const response = await api.encryptPayload(this.applicationId, payload);
      return response.encrypted_payload;
    } catch (error) {
      console.error('Payload encryption error:', error);
      return payload; // Return original on error
    }
  }

  /**
   * Decrypt payload using backend encryption engine
   */
  async decryptPayload(encryptedPayload) {
    if (!this.applicationId) {
      return encryptedPayload;
    }

    try {
      // Use backend decryption endpoint
      const response = await api.decryptPayload(this.applicationId, encryptedPayload);
      return response.decrypted_payload;
    } catch (error) {
      console.error('Payload decryption error:', error);
      return encryptedPayload; // Return original on error
    }
  }

  /**
   * Get field configuration
   */
  getFieldConfig(fieldName) {
    return this.fieldConfigs.get(fieldName);
  }

  /**
   * Check if a field is configured for encryption
   */
  isFieldEncrypted(fieldName) {
    const config = this.fieldConfigs.get(fieldName);
    return config && config.encryption_type !== 'none';
  }

  /**
   * Get encryption statistics
   */
  getStats() {
    return {
      enabled: this.enabled,
      applicationId: this.applicationId,
      totalFields: this.fieldConfigs.size,
      encryptedFields: Array.from(this.fieldConfigs.values()).filter(
        f => f.encryption_type !== 'none'
      ).length
    };
  }
}

// Global interceptor instance
const encryptionInterceptor = new EncryptionInterceptor();

export default encryptionInterceptor;
