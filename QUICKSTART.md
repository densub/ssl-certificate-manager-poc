# Quick Start Guide

Get the SSL Certificate Manager POC up and running in 5 minutes!

## Step 1: Start the Backend

Open a terminal and run:

```bash
cd ~/Desktop/ssl-certificate-manager-poc
./start-backend.sh
```

Wait for the message: `Running on http://127.0.0.1:5000`

## Step 2: Start the Frontend

Open a **new terminal** and run:

```bash
cd ~/Desktop/ssl-certificate-manager-poc
./start-frontend.sh
```

Wait for the message showing the local URL (usually `http://localhost:5173`)

## Step 3: Open the Dashboard

Open your browser and navigate to:
```
http://localhost:5173
```

You should see the SSL Certificate Manager dashboard!

## Step 4: Generate Test Certificates

In a **third terminal**, generate sample certificates for testing:

```bash
cd ~/Desktop/ssl-certificate-manager-poc
./generate-test-cert.sh
```

This creates test certificates in the `test-certificates/` directory.

## Step 5: Try It Out!

### Upload a Certificate

1. Click the **"Upload New"** tab
2. Click "Choose File" for Certificate File
3. Select `test-certificates/example.com.crt`
4. Click "Choose File" for Private Key File
5. Select `test-certificates/example.com.key`
6. Click **"Upload Certificate"**
7. Watch the automatic security analysis!

### View Certificate Details

1. Click the **"Certificates"** tab
2. Click **"Show Details"** on any certificate
3. Review security issues and recommendations

### Switch Certificate

1. Click **"Use This Certificate"** on any certificate
2. Enter the private key filename: `example.com.key`
3. Select server type: **Nginx** or **Apache**
4. Enter domain: `example.com`
5. Click **"Generate Configuration"**
6. Copy the generated configuration!

## Testing Security Analysis

Upload the weak certificate to see security warnings:

1. Go to **"Upload New"** tab
2. Upload `test-certificates/weak-cert.crt` and `test-certificates/weak-cert.key`
3. Notice the lower security score and warnings about:
   - Weak key size (1024-bit)
   - Short validity period (30 days)

## Stopping the Application

Press `Ctrl+C` in both terminal windows to stop the backend and frontend.

## Troubleshooting

**Backend connection error?**
- Make sure the backend is running (Step 1)
- Check that port 5000 is not in use
- Look for error messages in the backend terminal

**Frontend won't start?**
- Ensure Node.js is installed: `node --version`
- Try deleting `frontend/node_modules` and run `npm install` again

**Can't generate certificates?**
- Make sure OpenSSL is installed: `openssl version`
- On macOS, it should be pre-installed

## What's Next?

- Read the full [README.md](README.md) for detailed documentation
- Explore different certificate configurations
- Test with your own SSL certificates
- Review the generated server configurations

## Key Features to Test

1. **Certificate Upload**: Upload multiple certificates
2. **Security Analysis**: Review security scores and recommendations
3. **Certificate Comparison**: Upload both strong and weak certificates to compare
4. **Configuration Generation**: Generate configs for both Nginx and Apache
5. **Certificate Details**: Explore expiration dates, key sizes, and algorithms

Enjoy exploring the SSL Certificate Manager POC!
