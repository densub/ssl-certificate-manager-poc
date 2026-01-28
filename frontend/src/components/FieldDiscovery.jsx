import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  MenuItem,
  Select,
  FormControl,
  InputLabel,
  Alert,
  Tabs,
  Tab,
  CircularProgress,
  Tooltip,
  Grid,
  Card,
  CardContent,
  Switch,
  FormControlLabel
} from '@mui/material';
import {
  Search as SearchIcon,
  Settings as SettingsIcon,
  Security as SecurityIcon,
  Delete as DeleteIcon,
  Refresh as RefreshIcon,
  PlayArrow as RunIcon,
  Storage as StorageIcon,
  Api as ApiIcon,
  Lock as LockIcon,
  LockOpen as LockOpenIcon,
  Warning as WarningIcon
} from '@mui/icons-material';

const FieldDiscovery = ({ applicationId, onFieldsConfigured }) => {
  const [discoveredFields, setDiscoveredFields] = useState([]);
  const [configuredFields, setConfiguredFields] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [tabValue, setTabValue] = useState(0);
  const [configDialogOpen, setConfigDialogOpen] = useState(false);
  const [selectedField, setSelectedField] = useState(null);
  const [discoveryDialogOpen, setDiscoveryDialogOpen] = useState(false);

  // Discovery form state
  const [discoverySource, setDiscoverySource] = useState('runtime_payload');
  const [openApiUrl, setOpenApiUrl] = useState('');
  const [dbConnection, setDbConnection] = useState('');
  const [dbSchema, setDbSchema] = useState('public');
  const [testPayload, setTestPayload] = useState('{\n  "email": "user@example.com",\n  "password": "secret"\n}');

  // Field configuration state
  const [encryptionType, setEncryptionType] = useState('server_side');
  const [encryptionMethod, setEncryptionMethod] = useState('aes_256_gcm');

  // Available options
  const [encryptionTypes, setEncryptionTypes] = useState([]);
  const [encryptionMethods, setEncryptionMethods] = useState([]);

  useEffect(() => {
    if (applicationId) {
      fetchDiscoveredFields();
      fetchConfiguredFields();
      fetchEncryptionMethods();
    }
  }, [applicationId]);

  const fetchEncryptionMethods = async () => {
    try {
      const response = await fetch('http://localhost:5001/api/fields/methods');
      const data = await response.json();
      setEncryptionTypes(data.encryption_types || []);
      setEncryptionMethods(data.encryption_methods || []);
    } catch (err) {
      console.error('Error fetching encryption methods:', err);
    }
  };

  const fetchDiscoveredFields = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(
        `http://localhost:5001/api/fields/discovered?application_id=${applicationId}&configured=false`
      );

      if (!response.ok) {
        throw new Error('Failed to fetch discovered fields');
      }

      const data = await response.json();
      setDiscoveredFields(data.fields || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchConfiguredFields = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(
        `http://localhost:5001/api/fields/config/application/${applicationId}`
      );

      if (!response.ok) {
        throw new Error('Failed to fetch configured fields');
      }

      const data = await response.json();
      setConfiguredFields(data.fields || []);

      if (onFieldsConfigured) {
        onFieldsConfigured(data.fields);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDiscover = async () => {
    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      let requestBody = {
        application_id: applicationId,
        source: discoverySource,
        config: {}
      };

      if (discoverySource === 'runtime_payload') {
        requestBody.config = {
          endpoint: '/api/test',
          method: 'POST',
          payload: JSON.parse(testPayload),
          direction: 'request'
        };
      } else if (discoverySource === 'openapi' && openApiUrl) {
        requestBody.config = {
          openapi_url: openApiUrl
        };
      } else if (discoverySource === 'database_postgresql' && dbConnection) {
        requestBody.config = {
          connection_string: dbConnection,
          schema: dbSchema
        };
      }

      const response = await fetch('http://localhost:5001/api/fields/discover', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      });

      if (!response.ok) {
        throw new Error('Discovery failed');
      }

      const data = await response.json();
      setSuccess(`Discovered ${data.discovered_count} fields`);
      setDiscoveryDialogOpen(false);

      // Refresh discovered fields
      await fetchDiscoveredFields();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleConfigureField = (field) => {
    setSelectedField(field);
    setEncryptionType(field.encryption_type || 'server_side');
    setEncryptionMethod(field.encryption_method || 'aes_256_gcm');
    setConfigDialogOpen(true);
  };

  const handleSaveConfiguration = async () => {
    if (!selectedField) return;

    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      const requestBody = {
        application_id: applicationId,
        field_name: selectedField.field_name,
        field_path: selectedField.field_path,
        field_type: selectedField.field_type,
        encryption_type: encryptionType,
        encryption_method: encryptionMethod,
        is_sensitive: selectedField.is_sensitive || false,
        is_pii: selectedField.is_pii || false,
        source: selectedField.source,
        metadata: selectedField.metadata || {}
      };

      const response = await fetch('http://localhost:5001/api/fields/config', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      });

      if (!response.ok) {
        throw new Error('Configuration failed');
      }

      setSuccess('Field configured successfully');
      setConfigDialogOpen(false);

      // Refresh both lists
      await fetchDiscoveredFields();
      await fetchConfiguredFields();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteConfiguration = async (fieldId) => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`http://localhost:5001/api/fields/config/${fieldId}`, {
        method: 'DELETE',
      });

      if (!response.ok) {
        throw new Error('Delete failed');
      }

      setSuccess('Configuration deleted');
      await fetchConfiguredFields();
      await fetchDiscoveredFields();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const renderFieldChips = (field) => {
    return (
      <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
        {field.is_sensitive && (
          <Chip label="Sensitive" color="error" size="small" icon={<WarningIcon />} />
        )}
        {field.is_pii && (
          <Chip label="PII" color="warning" size="small" icon={<SecurityIcon />} />
        )}
        <Chip
          label={field.field_type}
          size="small"
          variant="outlined"
        />
        <Chip
          label={field.source}
          size="small"
          icon={field.source?.includes('database') ? <StorageIcon /> : <ApiIcon />}
        />
      </Box>
    );
  };

  const renderEncryptionStatus = (field) => {
    const isEncrypted = field.encryption_type && field.encryption_type !== 'none';

    return (
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        {isEncrypted ? (
          <>
            <LockIcon color="success" fontSize="small" />
            <Box>
              <Typography variant="body2" fontWeight="bold">
                {field.encryption_method?.toUpperCase()}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {field.encryption_type}
              </Typography>
            </Box>
          </>
        ) : (
          <>
            <LockOpenIcon color="disabled" fontSize="small" />
            <Typography variant="body2" color="text.secondary">
              Not Encrypted
            </Typography>
          </>
        )}
      </Box>
    );
  };

  return (
    <Box>
      {error && (
        <Alert severity="error" onClose={() => setError(null)} sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {success && (
        <Alert severity="success" onClose={() => setSuccess(null)} sx={{ mb: 2 }}>
          {success}
        </Alert>
      )}

      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
        <Typography variant="h5">Field Discovery & Encryption</Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Button
            variant="outlined"
            startIcon={<RefreshIcon />}
            onClick={() => {
              fetchDiscoveredFields();
              fetchConfiguredFields();
            }}
          >
            Refresh
          </Button>
          <Button
            variant="contained"
            startIcon={<SearchIcon />}
            onClick={() => setDiscoveryDialogOpen(true)}
          >
            Discover Fields
          </Button>
        </Box>
      </Box>

      <Paper sx={{ mb: 3 }}>
        <Tabs value={tabValue} onChange={(e, newValue) => setTabValue(newValue)}>
          <Tab label={`Discovered (${discoveredFields.length})`} />
          <Tab label={`Configured (${configuredFields.length})`} />
        </Tabs>

        {/* Discovered Fields Tab */}
        {tabValue === 0 && (
          <Box sx={{ p: 2 }}>
            {loading ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
                <CircularProgress />
              </Box>
            ) : discoveredFields.length === 0 ? (
              <Box sx={{ textAlign: 'center', p: 4 }}>
                <Typography color="text.secondary">
                  No fields discovered yet. Click "Discover Fields" to start.
                </Typography>
              </Box>
            ) : (
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Field Name</TableCell>
                      <TableCell>Field Path</TableCell>
                      <TableCell>Data Type</TableCell>
                      <TableCell>Properties</TableCell>
                      <TableCell>Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {discoveredFields.map((field) => (
                      <TableRow key={field.id}>
                        <TableCell>
                          <Typography variant="body2" fontWeight="bold">
                            {field.field_name}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
                            {field.field_path}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Chip label={field.data_type} size="small" />
                        </TableCell>
                        <TableCell>{renderFieldChips(field)}</TableCell>
                        <TableCell>
                          <Tooltip title="Configure Encryption">
                            <IconButton
                              size="small"
                              onClick={() => handleConfigureField(field)}
                            >
                              <SettingsIcon />
                            </IconButton>
                          </Tooltip>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </Box>
        )}

        {/* Configured Fields Tab */}
        {tabValue === 1 && (
          <Box sx={{ p: 2 }}>
            {loading ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
                <CircularProgress />
              </Box>
            ) : configuredFields.length === 0 ? (
              <Box sx={{ textAlign: 'center', p: 4 }}>
                <Typography color="text.secondary">
                  No fields configured yet.
                </Typography>
              </Box>
            ) : (
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Field Name</TableCell>
                      <TableCell>Field Path</TableCell>
                      <TableCell>Encryption Status</TableCell>
                      <TableCell>Properties</TableCell>
                      <TableCell>Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {configuredFields.map((field) => (
                      <TableRow key={field.id || field.field_name}>
                        <TableCell>
                          <Typography variant="body2" fontWeight="bold">
                            {field.field_name}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
                            {field.field_path}
                          </Typography>
                        </TableCell>
                        <TableCell>{renderEncryptionStatus(field)}</TableCell>
                        <TableCell>{renderFieldChips(field)}</TableCell>
                        <TableCell>
                          <Tooltip title="Edit Configuration">
                            <IconButton
                              size="small"
                              onClick={() => handleConfigureField(field)}
                            >
                              <SettingsIcon />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Delete Configuration">
                            <IconButton
                              size="small"
                              onClick={() => handleDeleteConfiguration(field.id)}
                            >
                              <DeleteIcon />
                            </IconButton>
                          </Tooltip>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </Box>
        )}
      </Paper>

      {/* Discovery Dialog */}
      <Dialog
        open={discoveryDialogOpen}
        onClose={() => setDiscoveryDialogOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>Discover Fields</DialogTitle>
        <DialogContent>
          <Box sx={{ pt: 2 }}>
            <FormControl fullWidth sx={{ mb: 3 }}>
              <InputLabel>Discovery Source</InputLabel>
              <Select
                value={discoverySource}
                onChange={(e) => setDiscoverySource(e.target.value)}
                label="Discovery Source"
              >
                <MenuItem value="runtime_payload">Runtime Payload (Request/Response)</MenuItem>
                <MenuItem value="openapi">OpenAPI/Swagger Spec</MenuItem>
                <MenuItem value="database_postgresql">PostgreSQL Database</MenuItem>
                <MenuItem value="database_mongodb">MongoDB Database</MenuItem>
              </Select>
            </FormControl>

            {discoverySource === 'runtime_payload' && (
              <TextField
                fullWidth
                multiline
                rows={8}
                label="Sample JSON Payload"
                value={testPayload}
                onChange={(e) => setTestPayload(e.target.value)}
                helperText="Paste a sample request or response payload"
                sx={{ fontFamily: 'monospace' }}
              />
            )}

            {discoverySource === 'openapi' && (
              <TextField
                fullWidth
                label="OpenAPI Spec URL"
                value={openApiUrl}
                onChange={(e) => setOpenApiUrl(e.target.value)}
                placeholder="https://api.example.com/openapi.json"
                helperText="URL to your OpenAPI/Swagger specification"
              />
            )}

            {discoverySource === 'database_postgresql' && (
              <>
                <TextField
                  fullWidth
                  label="Database Connection String"
                  value={dbConnection}
                  onChange={(e) => setDbConnection(e.target.value)}
                  placeholder="postgresql://user:password@localhost:5432/dbname"
                  sx={{ mb: 2 }}
                />
                <TextField
                  fullWidth
                  label="Schema Name"
                  value={dbSchema}
                  onChange={(e) => setDbSchema(e.target.value)}
                  placeholder="public"
                />
              </>
            )}
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDiscoveryDialogOpen(false)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={handleDiscover}
            disabled={loading}
            startIcon={loading ? <CircularProgress size={16} /> : <RunIcon />}
          >
            Run Discovery
          </Button>
        </DialogActions>
      </Dialog>

      {/* Configuration Dialog */}
      <Dialog
        open={configDialogOpen}
        onClose={() => setConfigDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>
          Configure Encryption: {selectedField?.field_name}
        </DialogTitle>
        <DialogContent>
          <Box sx={{ pt: 2 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Field Path: <code>{selectedField?.field_path}</code>
            </Typography>

            <FormControl fullWidth sx={{ mb: 2 }}>
              <InputLabel>Encryption Type</InputLabel>
              <Select
                value={encryptionType}
                onChange={(e) => setEncryptionType(e.target.value)}
                label="Encryption Type"
              >
                {encryptionTypes.map((type) => (
                  <MenuItem key={type} value={type}>
                    {type.replace(/_/g, ' ').toUpperCase()}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <FormControl fullWidth>
              <InputLabel>Encryption Method</InputLabel>
              <Select
                value={encryptionMethod}
                onChange={(e) => setEncryptionMethod(e.target.value)}
                label="Encryption Method"
              >
                {encryptionMethods.map((method) => (
                  <MenuItem key={method} value={method}>
                    {method.toUpperCase()}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfigDialogOpen(false)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={handleSaveConfiguration}
            disabled={loading}
          >
            Save Configuration
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default FieldDiscovery;
