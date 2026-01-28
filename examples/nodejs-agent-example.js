/**
 * QuantumGuard Agent - Node.js/React Example
 *
 * This example shows how to integrate QuantumGuard with a Node.js/React application.
 * Install: npm install axios crypto
 */

const axios = require('axios');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

class QuantumGuardAgent {
  constructor(config) {
    this.apiKey = config.apiKey;
    this.applicationId = config.applicationId;
    this.dashboardUrl = config.dashboardUrl || 'http://localhost:5001';
    this.webhookSecret = config.webhookSecret;
    this.webhookEndpoint = config.webhookEndpoint || '/api/quantumguard/config-update';
    this.autoDiscover = config.autoDiscover !== false;

    this.client = axios.create({
      baseURL: this.dashboardUrl,
      headers: {
        'Authorization': `Bearer ${this.apiKey}`,
        'Content-Type': 'application/json'
      }
    });
  }

  /**
   * Start the agent
   */
  async start() {
    console.log('🔮 QuantumGuard Agent starting...');

    try {
      // Test connection
      await this.healthCheck();
      console.log('✓ Connected to QuantumGuard Dashboard');

      // Auto-discover fields if enabled
      if (this.autoDiscover) {
        await this.discoverFields();
      }

      console.log('✓ QuantumGuard Agent started successfully');
    } catch (error) {
      console.error('✗ Failed to start QuantumGuard Agent:', error.message);
      throw error;
    }
  }

  /**
   * Health check
   */
  async healthCheck() {
    const response = await this.client.get('/api/integration/health');
    return response.data;
  }

  /**
   * Auto-discover React form fields
   */
  async discoverReactFields(options = {}) {
    console.log('🔍 Discovering React fields...');

    const scanPaths = options.scanPaths || ['./src/components', './src/pages'];
    const fields = [];

    for (const scanPath of scanPaths) {
      const discovered = this._scanDirectory(scanPath);
      fields.push(...discovered);
    }

    console.log(`✓ Discovered ${fields.length} React fields`);

    // Register fields with dashboard
    if (fields.length > 0) {
      await this.registerFields(fields);
    }

    return fields;
  }

  /**
   * Scan directory for form fields (simplified for POC)
   */
  _scanDirectory(dirPath) {
    const fields = [];

    // In production, this would parse React components and extract form fields
    // For POC, return mock discovered fields
    const mockFields = [
      {
        type: 'input_field',
        fieldName: 'email',
        fieldType: 'email',
        location: {
          page: '/login',
          component: 'LoginForm',
          file: 'src/components/LoginForm.jsx'
        },
        sensitivity: 'medium',
        currentEncryption: {
          enabled: true,
          type: 'TLS 1.3',
          side: 'client'
        }
      },
      {
        type: 'input_field',
        fieldName: 'password',
        fieldType: 'password',
        location: {
          page: '/login',
          component: 'LoginForm',
          file: 'src/components/LoginForm.jsx'
        },
        sensitivity: 'high',
        currentEncryption: {
          enabled: true,
          type: 'Kyber-768',
          side: 'client'
        }
      },
      {
        type: 'input_field',
        fieldName: 'creditCard',
        fieldType: 'text',
        location: {
          page: '/checkout',
          component: 'PaymentForm',
          file: 'src/components/PaymentForm.jsx'
        },
        sensitivity: 'critical',
        currentEncryption: {
          enabled: true,
          type: 'AES-256-GCM',
          side: 'client'
        }
      }
    ];

    return mockFields;
  }

  /**
   * Discover backend API endpoints and database fields
   */
  async discoverBackendFields(options = {}) {
    console.log('🔍 Discovering backend fields...');

    // In production, analyze Express routes, database models, etc.
    const mockOutputFields = [
      {
        type: 'output_field',
        fieldName: 'userProfile',
        fieldType: 'object',
        destination: {
          type: 'database',
          table: 'users',
          column: 'profile_data'
        },
        dataFlow: 'backend_to_database',
        sensitivity: 'high',
        currentEncryption: {
          enabled: true,
          type: 'AES-256-GCM',
          side: 'server'
        },
        estimatedSize: '2.3 KB'
      },
      {
        type: 'output_field',
        fieldName: 'monthlyReport.pdf',
        fieldType: 'file',
        destination: {
          type: 'user_download',
          endpoint: '/api/reports/monthly'
        },
        dataFlow: 'backend_to_client',
        sensitivity: 'medium',
        currentEncryption: {
          enabled: false,
          type: null,
          side: null
        },
        estimatedSize: '1.5 MB'
      }
    ];

    console.log(`✓ Discovered ${mockOutputFields.length} backend fields`);

    if (mockOutputFields.length > 0) {
      await this.registerFields(mockOutputFields);
    }

    return mockOutputFields;
  }

  /**
   * Register fields with QuantumGuard dashboard
   */
  async registerFields(fields) {
    console.log(`📤 Registering ${fields.length} fields with QuantumGuard...`);

    try {
      const response = await this.client.post('/api/integration/fields/register', {
        applicationId: this.applicationId,
        fields: fields
      });

      console.log('✓ Fields registered successfully');
      console.log(`  - Input fields: ${response.data.totalInputFields}`);
      console.log(`  - Output fields: ${response.data.totalOutputFields}`);

      return response.data;
    } catch (error) {
      console.error('✗ Failed to register fields:', error.message);
      throw error;
    }
  }

  /**
   * Manually register a single field
   */
  async registerField(field) {
    return this.registerFields([field]);
  }

  /**
   * Handle webhook from QuantumGuard dashboard
   * Use this in your Express route handler
   */
  async handleConfigUpdate(req) {
    const signature = req.headers['x-quantumguard-signature'];
    const payload = req.body;

    // Verify signature
    if (!this.verifyWebhookSignature(payload, signature)) {
      return {
        status: 401,
        body: { error: 'Invalid webhook signature' }
      };
    }

    const { changeId, changes } = payload;
    console.log(`📥 Received config update: ${changeId}`);

    const results = [];

    for (const change of changes) {
      try {
        switch (change.action) {
          case 'update_encryption':
            await this._updateFieldEncryption(change.fieldName, change.newConfig);
            results.push({
              fieldName: change.fieldName,
              status: 'applied',
              message: 'Encryption updated successfully'
            });
            break;

          case 'enable_encryption':
            await this._enableFieldEncryption(change.fieldName, change.newConfig);
            results.push({
              fieldName: change.fieldName,
              status: 'applied',
              message: 'Encryption enabled'
            });
            break;

          case 'disable_encryption':
            await this._disableFieldEncryption(change.fieldName);
            results.push({
              fieldName: change.fieldName,
              status: 'applied',
              message: 'Encryption disabled'
            });
            break;

          default:
            results.push({
              fieldName: change.fieldName,
              status: 'skipped',
              message: `Unknown action: ${change.action}`
            });
        }
      } catch (error) {
        results.push({
          fieldName: change.fieldName,
          status: 'failed',
          message: error.message
        });
      }
    }

    // Confirm changes with dashboard
    await this.confirmConfigUpdate(changeId, results);

    return {
      status: 200,
      body: {
        status: 'completed',
        changeId,
        appliedAt: new Date().toISOString(),
        results
      }
    };
  }

  /**
   * Verify webhook signature
   */
  verifyWebhookSignature(payload, signature) {
    if (!this.webhookSecret) {
      console.warn('⚠ Webhook secret not configured, skipping signature verification');
      return true;
    }

    const expectedSignature = crypto
      .createHmac('sha256', this.webhookSecret)
      .update(JSON.stringify(payload))
      .digest('hex');

    return crypto.timingSafeEqual(
      Buffer.from(signature),
      Buffer.from(expectedSignature)
    );
  }

  /**
   * Confirm configuration update was applied
   */
  async confirmConfigUpdate(changeId, results) {
    try {
      await this.client.post('/api/integration/config/confirm', {
        changeId,
        results
      });
      console.log('✓ Configuration update confirmed');
    } catch (error) {
      console.error('✗ Failed to confirm config update:', error.message);
    }
  }

  /**
   * Internal: Update field encryption
   */
  async _updateFieldEncryption(fieldName, newConfig) {
    console.log(`  🔄 Updating encryption for ${fieldName}:`, newConfig);

    // In production, this would:
    // 1. Update encryption configuration in your application
    // 2. Reload encryption keys if needed
    // 3. Update middleware/interceptors
    // 4. Potentially re-encrypt existing data

    // For POC, simulate the update
    await new Promise(resolve => setTimeout(resolve, 500));

    console.log(`  ✓ Encryption updated for ${fieldName}`);
  }

  /**
   * Internal: Enable field encryption
   */
  async _enableFieldEncryption(fieldName, config) {
    console.log(`  🔐 Enabling encryption for ${fieldName}`);
    await this._updateFieldEncryption(fieldName, config);
  }

  /**
   * Internal: Disable field encryption
   */
  async _disableFieldEncryption(fieldName) {
    console.log(`  🔓 Disabling encryption for ${fieldName}`);

    // In production, carefully handle disabling encryption
    await new Promise(resolve => setTimeout(resolve, 500));

    console.log(`  ✓ Encryption disabled for ${fieldName}`);
  }

  /**
   * Discover all fields (convenience method)
   */
  async discoverFields() {
    const inputFields = await this.discoverReactFields();
    const outputFields = await this.discoverBackendFields();

    return {
      inputFields,
      outputFields,
      total: inputFields.length + outputFields.length
    };
  }

  /**
   * Get public key for client-side encryption
   */
  async getPublicKey(encryptionType = 'Kyber-768') {
    const response = await this.client.post('/api/integration/encryption/keys', {
      encryptionType
    });
    return response.data.keys.publicKey;
  }
}

// ============================================================================
// USAGE EXAMPLE
// ============================================================================

// In your Express app:
/*
const express = require('express');
const app = express();
const QuantumGuardAgent = require('./quantumguard-agent');

// Initialize agent
const agent = new QuantumGuardAgent({
  apiKey: process.env.QUANTUMGUARD_API_KEY,
  applicationId: 'myapp-prod',
  dashboardUrl: 'http://localhost:5001',
  webhookSecret: process.env.QUANTUMGUARD_WEBHOOK_SECRET,
  autoDiscover: true
});

// Start agent
agent.start().catch(console.error);

// Webhook endpoint
app.post('/api/quantumguard/config-update', async (req, res) => {
  const result = await agent.handleConfigUpdate(req);
  res.status(result.status).json(result.body);
});

// Start server
app.listen(3000, () => {
  console.log('Server running on port 3000');
});
*/

module.exports = QuantumGuardAgent;
