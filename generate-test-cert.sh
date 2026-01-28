#!/bin/bash

echo "Generating test SSL certificate for POC demonstration..."
echo ""

# Create a temporary directory for test certificates
mkdir -p test-certificates

cd test-certificates

# Generate a self-signed certificate
echo "Creating self-signed certificate for example.com..."
openssl req -x509 \
    -newkey rsa:4096 \
    -keyout example.com.key \
    -out example.com.crt \
    -days 365 \
    -nodes \
    -subj "/C=US/ST=California/L=San Francisco/O=Example Inc/OU=IT/CN=example.com"

echo ""
echo "Creating self-signed certificate with weak encryption (for testing security analysis)..."
openssl req -x509 \
    -newkey rsa:1024 \
    -keyout weak-cert.key \
    -out weak-cert.crt \
    -days 30 \
    -nodes \
    -subj "/C=US/ST=California/L=San Francisco/O=Example Inc/OU=IT/CN=weak.example.com"

echo ""
echo "Test certificates generated successfully!"
echo ""
echo "Files created in test-certificates/:"
echo "  - example.com.crt (Strong 4096-bit RSA certificate, valid for 365 days)"
echo "  - example.com.key (Private key for example.com.crt)"
echo "  - weak-cert.crt (Weak 1024-bit RSA certificate, valid for 30 days)"
echo "  - weak-cert.key (Private key for weak-cert.crt)"
echo ""
echo "You can upload these to the SSL Certificate Manager to test:"
echo "  1. Security analysis and scoring"
echo "  2. Certificate switching functionality"
echo "  3. Security recommendations"
echo ""
