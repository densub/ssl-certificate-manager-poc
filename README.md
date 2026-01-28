Visit the site:
https://quantum-guard-0d3627b0.base44.app/


# 🔮 QuantumGuard - Quantum-Ready Encryption Management Platform

A next-generation security dashboard that visualizes and manages encryption at every layer of your application. QuantumGuard provides one-click encryption configuration, quantum-proof options, and automatic certificate management from trusted providers.

## 🚀 Key Features

### 🔄 Layer-Based Encryption Visualization
- **Visual Topology View**: See encryption at every layer (Browser → Frontend → Backend → Database)
- **Real-time Status**: Monitor encryption status across your entire application stack
- **Interactive Configuration**: Click any layer to modify its encryption settings

### 🛡️ Quantum-Proof Security
- **Kyber Post-Quantum Cryptography**: Future-proof your application against quantum computing threats
- **Multiple Encryption Options**: TLS 1.3, TLS 1.2, AES-256-GCM, and Kyber-768
- **Automatic Recommendations**: Smart suggestions for optimal security configuration

### 📊 Input Field Tracking
- **Automatic Discovery**: All input fields are automatically tracked and monitored
- **Encryption Status**: See which fields are protected and with what encryption type
- **Sensitive Data Protection**: Critical fields automatically use quantum-proof encryption

### ⚡ One-Click Configuration
- **No Manual Uploads**: Select encryption type, QuantumGuard handles the rest
- **Automatic Certificate Provisioning**: Certificates obtained from trusted providers automatically
- **Zero-Downtime Switching**: Change encryption types without service interruption

## 🎨 Technology Stack

### Frontend
- **React 18** - Modern UI framework
- **Vite 5** - Lightning-fast build tool
- **CSS3** - Custom gradient-based design system
- **Axios** - HTTP client for API communication

### Backend
- **Python 3.8+** - Server runtime
- **Flask 3.0** - Lightweight web framework
- **Cryptography** - Certificate analysis and encryption
- **pyOpenSSL** - SSL/TLS support

## 📁 Project Structure

```
ssl-certificate-manager-poc/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.jsx              # Main dashboard container
│   │   │   ├── EncryptionTopology.jsx     # Layer visualization
│   │   │   ├── EncryptionSelector.jsx     # Encryption type selector modal
│   │   │   └── InputFieldTracker.jsx      # Input field monitoring
│   │   ├── services/
│   │   │   └── api.js                     # API service layer
│   │   └── App.jsx                        # Application root
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── routes.py                      # API endpoints
│   │   ├── certificate_analyzer.py        # Certificate analysis
│   │   └── web_server_manager.py          # Config generation
│   ├── certificates/                      # Certificate storage
│   ├── requirements.txt
│   └── run.py
└── README.md
```

## 🛠️ Setup Instructions

### Prerequisites

- **Python 3.8 or higher**
- **Node.js 20.19.0 or higher** (or Node 21.x)
- **npm** package manager

### Quick Start

#### 1. Start the Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Backend will be available at: **http://localhost:5001**

#### 2. Start the Frontend

Open a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend will be available at: **http://localhost:5173**

#### 3. Access QuantumGuard

Open your browser and navigate to:
```
http://localhost:5173
```

## 🎯 Using QuantumGuard

### Encryption Layer Management

1. **View Your Security Stack**
   - See all encryption layers from browser to database
   - Each layer shows current encryption type and security status
   - Quantum-proof layers are highlighted with special badges

2. **Configure Encryption**
   - Click "Configure" on any layer
   - Select from available encryption options:
     - **Kyber (Post-Quantum)** - Quantum-resistant encryption (Recommended for sensitive data)
     - **TLS 1.3** - Modern TLS protocol (Recommended for web traffic)
     - **TLS 1.2** - Standard TLS protocol (Wide compatibility)
     - **AES-256-GCM** - Strong encryption for data at rest
   - Click "Apply Encryption"
   - QuantumGuard automatically provisions and configures certificates

3. **Monitor Input Fields**
   - Switch to "Input Field Tracking" tab
   - See all tracked input fields across your application
   - View encryption status for each field
   - Identify which fields use quantum-proof protection

### Available Encryption Layers

#### 🌐 Browser to Frontend
- Secures HTTPS connections from users to your web application
- Recommended: TLS 1.3 or Kyber for maximum security

#### ⚡ Frontend to Backend
- Protects API communication between React app and server
- Recommended: Kyber for quantum-proof API security

#### 🗄️ Backend to Database
- Encrypts data in transit to your database
- Recommended: AES-256-GCM for data at rest, Kyber for data in transit

## 🔐 Security Features

### Quantum-Proof Encryption

QuantumGuard uses **Kyber-768**, a post-quantum cryptographic algorithm based on lattice-based cryptography. This protects your data against future quantum computing attacks that could break traditional encryption methods.

### Automatic Certificate Management

- No manual certificate uploads required
- Certificates obtained from trusted providers automatically
- Automatic renewal and rotation
- Zero-downtime certificate switching

### Input Field Protection

- Automatic discovery of all input fields
- Real-time encryption status monitoring
- Quantum-proof protection for sensitive fields (passwords, credit cards, etc.)
- Compliance tracking and reporting

## 📊 Dashboard Features

### Visual Indicators

- **🔮 Quantum-Proof** - Purple gradient, animated badge
- **🔒 Secure** - Green gradient, high security
- **🔐 Standard** - Blue gradient, standard security
- **⚠️ Insecure** - Red gradient, needs attention

### Statistics

- Total fields tracked
- Encrypted field count
- Quantum-proof field count
- Real-time activity monitoring

## 🚧 POC Limitations

This is a proof-of-concept with the following limitations:

1. **Simulated Certificate Provisioning**: Actual certificate provisioning is simulated
2. **No Backend Integration**: Configuration changes are not applied to real servers
3. **Mock Data**: Input field tracking uses mock data
4. **No User Authentication**: Single-user POC (no login system)
5. **Local Storage**: All data stored in memory (no database)

## 🔮 Production Roadmap

To make this production-ready, implement:

1. **Real Certificate Provisioning**
   - Integration with Let's Encrypt
   - Support for commercial CAs
   - Automated renewal workflows

2. **Server Integration**
   - SSH/API integration for config deployment
   - Automated nginx/Apache reloading
   - Health checks and rollback mechanisms

3. **Enhanced Security**
   - Multi-user authentication
   - Role-based access control (RBAC)
   - Audit logging and compliance reporting

4. **Advanced Features**
   - Real input field discovery via JavaScript injection
   - Automated security scanning
   - Compliance reporting (PCI-DSS, HIPAA, SOC 2)
   - Integration with security information and event management (SIEM)

5. **Quantum Cryptography**
   - Full Kyber implementation
   - Hybrid classical + post-quantum schemes
   - Quantum key distribution (QKD) support

## 🎨 Design Philosophy

QuantumGuard uses a modern, gradient-based design system:

- **Primary Gradient**: Purple to violet (#667eea → #764ba2)
- **Quantum Accent**: Purple with animated pulse effects
- **Security Colors**: Green (secure), Blue (standard), Red (warning)
- **Typography**: Clean, modern sans-serif with gradient text for headings

## 📝 API Endpoints

### Health Check
- **GET** `/api/health` - Check API status

### Certificate Management
- **GET** `/api/certificates` - List all certificates
- **POST** `/api/certificates/upload` - Upload a certificate (POC only)
- **GET** `/api/certificates/<filename>/analyze` - Analyze a certificate
- **POST** `/api/certificates/switch` - Generate configuration

### Server Information
- **GET** `/api/servers/supported` - Get supported web servers

## 🐛 Troubleshooting

### Backend Connection Error
- Ensure Flask backend is running on port 5001
- Check that no other service is using port 5001
- Verify the API URL in `frontend/src/services/api.js`

### Frontend Build Errors
- Ensure Node.js version compatibility
- Delete `node_modules` and run `npm install` again
- Clear npm cache: `npm cache clean --force`

### Port Already in Use (macOS)
If port 5000 is in use by AirPlay:
- System Preferences → General → AirDrop & Handoff
- Disable "AirPlay Receiver"

## 🌟 Key Differentiators

**Traditional SSL Management:**
- Manual certificate uploads
- Complex configuration
- No quantum protection
- Limited visibility

**QuantumGuard:**
- ✅ Automatic certificate provisioning
- ✅ One-click encryption switching
- ✅ Quantum-proof options (Kyber)
- ✅ Full application layer visibility
- ✅ Input field tracking
- ✅ Modern, intuitive interface

## 📚 Learn More

### Quantum-Safe Cryptography
- [NIST Post-Quantum Cryptography](https://csrc.nist.gov/projects/post-quantum-cryptography)
- [Kyber Specification](https://pq-crystals.org/kyber/)

### Best Practices
- Always use TLS 1.3 or higher for web traffic
- Consider quantum-proof encryption for long-term data protection
- Regularly monitor and rotate certificates
- Track encryption status of all sensitive input fields

## 🤝 Contributing

This is a POC project. For production use, please ensure:
- Proper security audits
- Compliance with relevant regulations
- Professional cryptographic review
- Load testing and performance optimization

## 📄 License

This is a proof-of-concept project for demonstration purposes.

---

**Built with 🔮 for a quantum-secure future**
