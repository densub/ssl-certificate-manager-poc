#!/bin/bash

###############################################################################
# QuantumGuard Remote Server Setup Script
#
# This script prepares a remote server for QuantumGuard integration by:
# 1. Installing required dependencies (nginx, OpenSSL)
# 2. Creating a sample web application
# 3. Generating SSL certificates
# 4. Creating quantumguard.yaml configuration file
# 5. Setting up proper permissions
#
# Usage:
#   chmod +x server-setup.sh
#   sudo ./server-setup.sh
###############################################################################

set -e  # Exit on error

echo "======================================================================"
echo "  QuantumGuard Remote Server Setup"
echo "======================================================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "❌ Please run as root (sudo ./server-setup.sh)"
    exit 1
fi

# Detect OS
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$ID
else
    echo "❌ Cannot detect OS"
    exit 1
fi

echo "✓ Detected OS: $OS"
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
if [ "$OS" = "ubuntu" ] || [ "$OS" = "debian" ]; then
    apt-get update -qq
    apt-get install -y nginx openssl python3 python3-pip > /dev/null 2>&1
elif [ "$OS" = "centos" ] || [ "$OS" = "rhel" ] || [ "$OS" = "fedora" ]; then
    yum install -y nginx openssl python3 python3-pip > /dev/null 2>&1
else
    echo "⚠️  Unsupported OS. Please install nginx and openssl manually."
fi
echo "✓ Dependencies installed"
echo ""

# Create application directory
APP_DIR="/var/www/quantumguard-demo"
echo "📁 Creating application directory: $APP_DIR"
mkdir -p $APP_DIR
mkdir -p $APP_DIR/public
mkdir -p $APP_DIR/config
mkdir -p $APP_DIR/logs

# Create sample application files
echo "📝 Creating sample application files..."

# Create a simple index.html
cat > $APP_DIR/public/index.html <<'EOF'
<!DOCTYPE html>
<html>
<head>
    <title>QuantumGuard Demo Application</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .container {
            background: rgba(255,255,255,0.1);
            backdrop-filter: blur(10px);
            padding: 30px;
            border-radius: 15px;
        }
        h1 { margin-top: 0; }
        .status {
            background: rgba(0,255,0,0.2);
            padding: 15px;
            border-radius: 8px;
            margin: 20px 0;
        }
        input, button {
            display: block;
            width: 100%;
            padding: 10px;
            margin: 10px 0;
            border-radius: 5px;
            border: none;
        }
        button {
            background: #4CAF50;
            color: white;
            cursor: pointer;
            font-weight: bold;
        }
        button:hover { background: #45a049; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔮 QuantumGuard Demo Application</h1>
        <div class="status">
            ✓ Server is running<br>
            ✓ SSL/TLS encryption enabled<br>
            ✓ Ready for QuantumGuard integration
        </div>
        <h2>Sample Form (for field tracking)</h2>
        <form>
            <input type="text" placeholder="Username" id="username">
            <input type="password" placeholder="Password" id="password">
            <input type="email" placeholder="Email" id="email">
            <input type="text" placeholder="Phone Number" id="phone">
            <button type="submit">Submit</button>
        </form>
    </div>
</body>
</html>
EOF

# Generate SSL certificate
echo "🔐 Generating SSL certificate..."
SSL_DIR="/etc/nginx/ssl"
mkdir -p $SSL_DIR

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout $SSL_DIR/quantumguard-demo.key \
    -out $SSL_DIR/quantumguard-demo.crt \
    -subj "/C=US/ST=State/L=City/O=Organization/CN=quantumguard-demo.local" \
    > /dev/null 2>&1

echo "✓ SSL certificate generated"
echo ""

# Create nginx configuration
echo "⚙️  Configuring nginx..."
NGINX_CONF="/etc/nginx/sites-available/quantumguard-demo"

cat > $NGINX_CONF <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name _;

    # Redirect HTTP to HTTPS
    return 301 https://\$host\$request_uri;
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name _;

    # SSL Configuration
    ssl_certificate $SSL_DIR/quantumguard-demo.crt;
    ssl_certificate_key $SSL_DIR/quantumguard-demo.key;

    # TLS Configuration (will be managed by QuantumGuard)
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # Application root
    root $APP_DIR/public;
    index index.html;

    # Logs
    access_log $APP_DIR/logs/access.log;
    error_log $APP_DIR/logs/error.log;

    location / {
        try_files \$uri \$uri/ =404;
    }
}
EOF

# Enable site
if [ -d "/etc/nginx/sites-enabled" ]; then
    ln -sf $NGINX_CONF /etc/nginx/sites-enabled/
fi

echo "✓ Nginx configured"
echo ""

# Create quantumguard.yaml configuration file
echo "📄 Creating quantumguard.yaml configuration..."
cat > $APP_DIR/quantumguard.yaml <<'EOF'
# QuantumGuard Configuration File
# This file defines the encryption settings for your application

application:
  name: "QuantumGuard Demo Application"
  framework: "static-html"
  version: "1.0.0"
  description: "Demo application for testing QuantumGuard integration"

# Encryption layer configuration
layers:
  browser:
    encryptionType: "TLS 1.2"
    enabled: true
    status: "standard"

  frontend:
    encryptionType: "TLS 1.3"
    enabled: true
    status: "secure"

  backend:
    encryptionType: "AES-256-GCM"
    enabled: false
    status: "not-configured"

# User input fields (forms, API inputs)
inputFields:
  - name: "username"
    type: "text"
    page: "/index.html"
    encrypted: true
    encryptionType: "TLS 1.2"
    encryptionSide: "client"
    sensitivity: "medium"
    description: "User login username"

  - name: "password"
    type: "password"
    page: "/index.html"
    encrypted: true
    encryptionType: "TLS 1.2"
    encryptionSide: "client"
    sensitivity: "critical"
    description: "User login password"

  - name: "email"
    type: "email"
    page: "/index.html"
    encrypted: true
    encryptionType: "TLS 1.2"
    encryptionSide: "client"
    sensitivity: "medium"
    description: "User email address"

  - name: "phone"
    type: "text"
    page: "/index.html"
    encrypted: false
    encryptionType: "None"
    encryptionSide: "server"
    sensitivity: "low"
    description: "User phone number"

# Application outputs (database, files, API responses)
outputFields:
  - name: "userProfile"
    type: "object"
    destination: "Database"
    table: "users"
    encrypted: false
    encryptionType: "None"
    encryptionSide: "server"
    dataSize: "1.5 KB"
    description: "User profile data"

  - name: "sessionData"
    type: "object"
    destination: "Database"
    table: "sessions"
    encrypted: false
    encryptionType: "None"
    encryptionSide: "server"
    dataSize: "512 B"
    description: "User session information"

  - name: "activityLog"
    type: "file"
    destination: "File System"
    path: "$APP_DIR/logs/activity.log"
    encrypted: false
    encryptionType: "None"
    encryptionSide: "server"
    dataSize: "2.3 MB"
    description: "User activity logs"

# Database encryption settings (optional)
database:
  type: "postgresql"
  encryptionAtRest: false
  encryptionInTransit: true
  connectionString: "encrypted"

# Monitoring and compliance
monitoring:
  enabled: true
  logEncryptionEvents: true
  alertOnWeakEncryption: true

compliance:
  standards:
    - "GDPR"
    - "HIPAA"
  dataRetention: "90 days"
  encryptionRequired: true
EOF

echo "✓ quantumguard.yaml created"
echo ""

# Set permissions
echo "🔒 Setting permissions..."
chown -R www-data:www-data $APP_DIR
chmod -R 755 $APP_DIR
chmod 644 $APP_DIR/quantumguard.yaml
chmod 600 $SSL_DIR/quantumguard-demo.key
chmod 644 $SSL_DIR/quantumguard-demo.crt

# Create a user for QuantumGuard SSH access
echo "👤 Creating quantumguard user for SSH access..."
if ! id "quantumguard" &>/dev/null; then
    useradd -m -s /bin/bash quantumguard
    echo "quantumguard:QuantumGuard2024!" | chpasswd

    # Add to sudoers for nginx operations (with NOPASSWD for specific commands)
    echo "quantumguard ALL=(ALL) NOPASSWD: /usr/sbin/nginx -t, /usr/sbin/nginx -s reload, /bin/systemctl reload nginx, /bin/systemctl restart nginx" > /etc/sudoers.d/quantumguard
    chmod 440 /etc/sudoers.d/quantumguard

    # Add read access to nginx config
    usermod -a -G www-data quantumguard
fi

echo "✓ User created: quantumguard (password: QuantumGuard2024!)"
echo ""

# Test nginx configuration
echo "🧪 Testing nginx configuration..."
nginx -t > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "✓ Nginx configuration valid"
else
    echo "❌ Nginx configuration has errors"
    nginx -t
    exit 1
fi

# Restart nginx
echo "🔄 Restarting nginx..."
systemctl restart nginx
systemctl enable nginx > /dev/null 2>&1
echo "✓ Nginx restarted"
echo ""

# Display server information
SERVER_IP=$(hostname -I | awk '{print $1}')
echo "======================================================================"
echo "  ✅ Setup Complete!"
echo "======================================================================"
echo ""
echo "Server Information:"
echo "  • IP Address: $SERVER_IP"
echo "  • Application Directory: $APP_DIR"
echo "  • Configuration File: $APP_DIR/quantumguard.yaml"
echo "  • SSL Certificate: $SSL_DIR/quantumguard-demo.crt"
echo "  • Nginx Config: $NGINX_CONF"
echo ""
echo "SSH Access for QuantumGuard:"
echo "  • Username: quantumguard"
echo "  • Password: QuantumGuard2024!"
echo "  • Application Path: $APP_DIR"
echo ""
echo "Test your server:"
echo "  • HTTP:  http://$SERVER_IP"
echo "  • HTTPS: https://$SERVER_IP (self-signed certificate)"
echo ""
echo "Next Steps:"
echo "  1. Update your SSH password: passwd quantumguard"
echo "  2. Optionally set up SSH key authentication"
echo "  3. Add this server to QuantumGuard dashboard"
echo "  4. Configure encryption settings through QuantumGuard"
echo ""
echo "QuantumGuard will be able to:"
echo "  ✓ Read nginx SSL/TLS configuration"
echo "  ✓ Read quantumguard.yaml field definitions"
echo "  ✓ Update encryption settings"
echo "  ✓ Modify TLS protocols and ciphers"
echo "  ✓ Track input/output field encryption"
echo ""
echo "======================================================================"
