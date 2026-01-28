# Discovery System - Quick Start Guide

## 🚀 Quick Setup (2 Minutes)

### Step 1: Add Your Express Application

1. Navigate to the **Applications** page
2. Click **"+ Add Application"**
3. Fill in the form:

```yaml
Application Name: My Express App
URL: https://myapp.example.com
SSH Host: 192.168.1.100 (or your server IP)
SSH Port: 22
SSH Username: ubuntu (or your SSH user)
SSH Password: your-password
Application Path: /home/ubuntu/my-express-app
Web Server: nginx (or apache)
Framework: express
```

4. Click **"Add Application"**

### Step 2: Wait for Discovery

The system will automatically:
- ✅ Connect via SSH
- ✅ Scan your application files
- ✅ Discover input/output fields
- ✅ Analyze sensitivity
- ✅ Generate recommendations

**Takes 10-30 seconds** depending on application size.

### Step 3: View Discovered Fields

Open the **Dashboard** for your application and switch between tabs:

**📝 Input Field Tracking**
- See all form inputs, API request fields
- Check sensitivity (PII, Sensitive Data)
- Configure encryption per field

**📤 Output Field Tracking**
- See database writes, API responses
- Monitor data being stored/transmitted
- Set encryption for sensitive outputs

### Step 4: Configure Encryption for Sensitive Fields

For any field marked as 🔴 Sensitive or ⚠️ PII:

1. Click **"Configure"** button
2. Select encryption type: **Client-side** (recommended for inputs)
3. Choose method: **AES-256-GCM** (recommended)
4. Click **"Save"**

✅ **Done!** The field is now configured for encryption.

---

## 📊 What Gets Discovered

### Input Fields ✅

| Source | Example | Detected As |
|--------|---------|------------|
| HTML Forms | `<input name="email">` | Input field: email |
| Express Routes | `req.body.password` | API input: password |
| React Components | `<TextField name="username">` | Component input: username |
| API Bodies | `const {email} = req.body` | Request field: email |

### Output Fields ✅

| Source | Example | Detected As |
|--------|---------|------------|
| MongoDB | `db.users.insertOne({email})` | DB write: email → MongoDB |
| SQL | `INSERT INTO users (email)` | DB write: email → SQL |
| API Response | `res.json({userData})` | API output: userData |
| ORM | `User.create({email})` | DB write: email → ORM |

### Sensitivity Detection ✅

**Automatically flagged as Sensitive:**
- `password`, `secret`, `token`, `key`, `auth`
- `ssn`, `credit`, `card`, `cvv`, `pin`
- `account`, `salary`, `medical`

**Automatically flagged as PII:**
- `email`, `phone`, `address`, `name`
- `dob`, `passport`, `license`

---

## 🎯 Example Discovery Output

After adding your Express app, you'll see:

**Discovered Input Fields:**
```
✓ email (PII) - POST /api/register - Encryption recommended
✓ password (Sensitive) - POST /api/login - Encryption recommended
✓ username - POST /api/register
✓ firstName - POST /api/profile
✓ phone (PII) - POST /api/profile - Encryption recommended
```

**Discovered Output Fields:**
```
✓ userDocument (Sensitive) - MongoDB: users - Encryption recommended
✓ sessionToken (Sensitive) - API Response - Encryption recommended
✓ profileData - Database: profiles
```

**Summary & Recommendations:**
```
📊 Total: 15 input fields, 12 output fields
🔴 5 sensitive input fields need encryption
⚠️  6 output fields contain PII
💡 Recommendation: Enable client-side encryption for inputs
💡 Recommendation: Enable server-side encryption for database
```

---

## 🔧 Troubleshooting

### ❌ "No fields discovered"

**Check these:**
1. ✅ SSH connection works: `ssh username@host`
2. ✅ Application path is correct: `ls /path/to/app`
3. ✅ Application has `.js` or `.jsx` files
4. ✅ Files aren't all in `node_modules/`

### ❌ "SSH connection failed"

**Solutions:**
- Verify SSH credentials
- Check firewall/security groups allow SSH (port 22)
- Try key-based auth instead of password
- Test: `ssh username@host "echo test"`

### ❌ "Discovery timeout"

**For large apps:**
- Discovery scans up to 50 files per category
- This is normal and prevents performance issues
- All major files should still be discovered

---

## 🔐 Encryption Quick Reference

### For Input Fields (User Forms, API Requests)

**Recommended Configuration:**
- **Type**: Client-side
- **Method**: AES-256-GCM
- **Why**: Encrypts data before it leaves the browser

### For Output Fields (Database, Storage)

**Recommended Configuration:**
- **Type**: Server-side
- **Method**: AES-256-GCM
- **Why**: Encrypts data before storing in database

### For Highly Sensitive Data (Passwords, SSN, Cards)

**Recommended Configuration:**
- **Type**: End-to-end
- **Method**: Kyber-768 (quantum-proof)
- **Why**: Maximum security for critical data

---

## 📝 Manual Configuration (Alternative)

If auto-discovery doesn't work, create `quantumguard.yaml`:

```yaml
inputFields:
  - name: email
    type: email
    page: /register
    encrypted: true
    encryptionType: AES-256-GCM
    encryptionSide: client

  - name: password
    type: password
    page: /login
    encrypted: true
    encryptionType: Kyber-768
    encryptionSide: client

outputFields:
  - name: userDocument
    type: object
    destination: MongoDB
    encrypted: true
    encryptionType: AES-256-GCM
    encryptionSide: server
```

Place this file in your application root directory (`appPath`).

---

## 🎓 Best Practices

### 1. Start with High-Priority Fields
Focus on fields marked with:
- 🔴 **Sensitive** badge
- ⚠️ **PII** badge
- ⚡ **Encryption recommended** notification

### 2. Use Appropriate Encryption Side
- **User inputs** → Client-side encryption
- **Database writes** → Server-side encryption
- **Critical secrets** → End-to-end encryption

### 3. Monitor Encryption Coverage
- Check dashboard statistics
- Goal: 100% of sensitive fields encrypted
- Review recommendations regularly

### 4. Re-scan After Code Changes
When you add new:
- API endpoints
- Form fields
- Database models

Trigger a re-scan by updating the application configuration.

---

## 📚 More Resources

- **Full Guide**: See `ADVANCED_DISCOVERY_GUIDE.md`
- **API Details**: See `FIELD_DISCOVERY_ENCRYPTION.md`
- **Examples**: Check `examples/field_discovery_demo.py`
- **Architecture**: See `APPLICATION_ARCHITECTURE.md`

---

## ✅ Success Checklist

After setup, you should have:

- [x] Application added with SSH credentials
- [x] Discovery completed successfully
- [x] Input fields visible in dashboard
- [x] Output fields visible in dashboard
- [x] Sensitive fields identified (🔴 or ⚠️ badges)
- [x] Encryption configured for critical fields
- [x] Encryption coverage > 80%

**You're all set!** Your application data is now intelligently protected with field-level encryption. 🎉🔐
