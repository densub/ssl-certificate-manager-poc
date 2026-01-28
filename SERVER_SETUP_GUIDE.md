# QuantumGuard Server Setup Guide

This guide explains how to set up your remote server for QuantumGuard integration and test the bidirectional encryption management.

## 🚀 Quick Setup

### 1. Upload Setup Script to Your Server

```bash
# From your local machine, copy the setup script to your server
scp server-setup.sh user@your-server-ip:/tmp/
```

### 2. Run the Setup Script on Your Server

```bash
# SSH into your server
ssh user@your-server-ip

# Make the script executable
chmod +x /tmp/server-setup.sh

# Run as root
sudo /tmp/server-setup.sh
```

The script will:
- ✅ Install nginx and OpenSSL
- ✅ Create demo application at `/var/www/quantumguard-demo`
- ✅ Generate self-signed SSL certificate
- ✅ Configure nginx with SSL/TLS
- ✅ Create `quantumguard.yaml` configuration file
- ✅ Set up `quantumguard` user for SSH access (password: `QuantumGuard2024!`)

### 3. Note Your Server Details

After the setup completes, note down:
- **Server IP**: (displayed in the output)
- **SSH Username**: `quantumguard`
- **SSH Password**: `QuantumGuard2024!`
- **Application Path**: `/var/www/quantumguard-demo`

## 📝 Adding Your Server to QuantumGuard Dashboard

### 1. Open QuantumGuard Dashboard

```
http://localhost:5174/
```

### 2. Click "Create New Application"

### 3. Fill in the Form

**Step 1: Basic Information**
- **Application Name**: My Test Application
- **Application URL**: https://your-server-ip
- **Icon**: Choose any icon (e.g., 🚀)

**Step 2: SSH Connection**
- **SSH Host**: `your-server-ip`
- **SSH Port**: `22`
- **Username**: `quantumguard`
- **Authentication Method**: Password
- **Password**: `QuantumGuard2024!`

**Step 3: Application Details**
- **Application Path**: `/var/www/quantumguard-demo`
- **Web Server**: nginx
- **Config File Name**: `quantumguard.yaml`
- **Framework**: static-html

### 4. Click "Create Application"

QuantumGuard will now:
1. Connect to your server via SSH
2. Read nginx SSL/TLS configuration
3. Parse `quantumguard.yaml`
4. Populate the dashboard with real data

## 🔄 Testing Bidirectional Updates

Once your application is created, you can test updating configurations:

### Test 1: Update Field Encryption

1. **Open the Application Dashboard**
2. **Go to "Input Field Tracking" tab**
3. **Click "Configure" on any field**
4. **Change encryption settings**:
   - Example: Change username from TLS 1.2 to Kyber-768
5. **Click "Save"**

**What Happens**:
- ✅ QuantumGuard updates local dashboard
- ✅ Connects to server via SSH
- ✅ Writes updated `quantumguard.yaml` file
- ✅ You'll see success message in backend logs

**Verify on Server**:
```bash
ssh quantumguard@your-server-ip
cat /var/www/quantumguard-demo/quantumguard.yaml
# You should see the updated encryption settings
```

### Test 2: Update Layer Encryption

1. **Go to "Encryption Layers" tab**
2. **Click on a layer (e.g., "Browser to Frontend")**
3. **Select new encryption type**:
   - Example: Change from TLS 1.2 to TLS 1.3
4. **Click "Save"**

**What Happens**:
- ✅ Updates `quantumguard.yaml` on server
- ✅ For browser layer: Updates nginx configuration
- ✅ Backend logs show what nginx directives would be updated

### Test 3: Refresh Application Data

1. **Manually edit the YAML file on server**:
```bash
ssh quantumguard@your-server-ip
nano /var/www/quantumguard-demo/quantumguard.yaml
# Add a new input field or change encryption settings
```

2. **In QuantumGuard Dashboard**:
   - Click the "Refresh" button on your application
   - Dashboard will re-scan server and update with latest data

## 📊 Monitoring Backend Activity

### View Backend Logs

The backend logs show all SSH interactions:

```bash
# In your terminal where backend is running, you'll see:
✓ Field username updated on server
  → Updated /var/www/quantumguard-demo/quantumguard.yaml

✓ Layer browser updated on server
  → Would update nginx config with:
     ssl_protocols TLSv1.3;
     ssl_ciphers TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256;
  → Reload nginx: sudo nginx -s reload
```

## 🔐 Security Notes

### For Production Use:

1. **Change the Default Password**:
```bash
ssh quantumguard@your-server-ip
passwd
```

2. **Use SSH Key Authentication**:
```bash
# Generate SSH key pair
ssh-keygen -t rsa -b 4096

# Copy public key to server
ssh-copy-id quantumguard@your-server-ip

# In QuantumGuard, use "SSH Key" auth method
```

3. **Encrypt SSH Credentials**:
   - The POC stores credentials in memory
   - In production, encrypt credentials in database
   - Use vault services (AWS Secrets Manager, HashiCorp Vault)

4. **Use Proper SSL Certificates**:
   - Replace self-signed certificate with Let's Encrypt
```bash
sudo certbot --nginx -d your-domain.com
```

## 🧪 Testing Checklist

- [ ] Server setup script runs successfully
- [ ] Can access demo app via HTTPS (https://your-server-ip)
- [ ] Can create application in QuantumGuard dashboard
- [ ] Application shows real data from server
- [ ] Can update input field encryption
- [ ] Changes sync to `quantumguard.yaml` on server
- [ ] Can update layer encryption
- [ ] Backend logs show SSH operations
- [ ] Refresh button pulls latest data from server

## 🛠️ Troubleshooting

### Cannot Connect via SSH

**Error**: "Connection refused" or "Authentication failed"

**Solution**:
```bash
# Ensure SSH service is running
sudo systemctl status ssh
sudo systemctl start ssh

# Check firewall rules
sudo ufw allow 22/tcp
```

### Nginx Not Starting

**Error**: "nginx: [emerg] bind() to 0.0.0.0:443 failed"

**Solution**:
```bash
# Check if port 443 is in use
sudo netstat -tlnp | grep :443

# Test nginx config
sudo nginx -t

# View nginx error logs
sudo tail -f /var/log/nginx/error.log
```

### quantumguard.yaml Not Found

**Error**: "Config file not found"

**Solution**:
```bash
# Verify file exists
ls -la /var/www/quantumguard-demo/quantumguard.yaml

# Check permissions
sudo chown www-data:www-data /var/www/quantumguard-demo/quantumguard.yaml
sudo chmod 644 /var/www/quantumguard-demo/quantumguard.yaml
```

### Permission Denied When Updating Files

**Error**: "Permission denied" when syncing changes

**Solution**:
```bash
# Give quantumguard user write access
sudo chown quantumguard:www-data /var/www/quantumguard-demo/quantumguard.yaml
sudo chmod 664 /var/www/quantumguard-demo/quantumguard.yaml
```

## 📚 Files Created on Server

After setup, your server will have:

```
/var/www/quantumguard-demo/
├── public/
│   └── index.html                    # Demo web app
├── config/
├── logs/
│   ├── access.log
│   └── error.log
└── quantumguard.yaml                  # Configuration file

/etc/nginx/ssl/
├── quantumguard-demo.crt              # SSL certificate
└── quantumguard-demo.key              # SSL private key

/etc/nginx/sites-available/
└── quantumguard-demo                  # Nginx config

/etc/nginx/sites-enabled/
└── quantumguard-demo -> ../sites-available/quantumguard-demo
```

## 🎯 API Endpoints for Server Interaction

### Read Operations
```bash
# Get all applications
GET /api/applications

# Get specific application
GET /api/applications/{app_id}

# Get input fields
GET /api/applications/{app_id}/fields/input

# Get output fields
GET /api/applications/{app_id}/fields/output
```

### Write Operations
```bash
# Update field encryption
PUT /api/applications/{app_id}/fields/{field_type}/{field_id}
Body: {
  "encrypted": true,
  "encryptionType": "Kyber-768",
  "encryptionSide": "client"
}

# Update layer encryption
PUT /api/applications/{app_id}/layers/{layer_id}
Body: {
  "encryptionType": "TLS 1.3"
}

# Refresh from server
POST /api/applications/{app_id}/refresh
```

## 💡 What Happens Behind the Scenes

### When You Create an Application:

1. **Frontend** sends SSH credentials to backend
2. **Backend** connects to server via SSH
3. **Backend** reads nginx config: `/etc/nginx/nginx.conf` or `/etc/nginx/sites-enabled/*`
4. **Backend** parses SSL/TLS settings (protocols, ciphers)
5. **Backend** reads `quantumguard.yaml` from application path
6. **Backend** parses field definitions
7. **Backend** stores application data and SSH credentials (encrypted)
8. **Frontend** displays discovered data in dashboard

### When You Update Encryption Settings:

1. **Frontend** sends update request to backend
2. **Backend** updates local application data
3. **Backend** connects to server via stored SSH credentials
4. **Backend** writes updated `quantumguard.yaml` via SFTP
5. **Backend** (for nginx changes) updates SSL/TLS directives
6. **Backend** logs all operations
7. **Frontend** shows success/error message

### When You Refresh:

1. **Frontend** triggers refresh
2. **Backend** re-runs discovery process
3. **Backend** reads latest nginx config
4. **Backend** reads latest `quantumguard.yaml`
5. **Backend** updates dashboard with new data
6. **Frontend** displays updated information

## 🎉 Success!

If everything is working:
- ✅ You can see your server's real SSL/TLS configuration
- ✅ You can see real field definitions from `quantumguard.yaml`
- ✅ You can update encryption settings via the dashboard
- ✅ Changes are written back to the server
- ✅ Refreshing pulls latest data from server

You now have a fully functional bidirectional encryption management system!

## 📞 Next Steps

1. **Add More Fields**: Edit `quantumguard.yaml` on server to add more input/output fields
2. **Test Multiple Applications**: Run setup script on different servers
3. **Explore Layer Encryption**: Test different TLS versions and quantum-proof options
4. **Monitor Changes**: Watch backend logs to see real-time SSH interactions
5. **Production Hardening**: Implement SSH keys, encrypt credentials, use real SSL certs
