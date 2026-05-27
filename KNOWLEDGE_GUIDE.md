# MongoDB CSFLE - Complete Knowledge Guide

## 📖 Table of Contents

1. [Executive Summary](#executive-summary)
2. [What Problem Does This Solve?](#what-problem-does-this-solve)
3. [Core Concepts Explained with Analogies](#core-concepts-explained-with-analogies)
4. [How Our System Works](#how-our-system-works)
5. [Technical Architecture](#technical-architecture)
6. [Step-by-Step Data Flow](#step-by-step-data-flow)
7. [Real-World Usage](#real-world-usage)
8. [Security Best Practices](#security-best-practices)
9. [Troubleshooting Guide](#troubleshooting-guide)
10. [Glossary](#glossary)

---

## Executive Summary

### In One Sentence
This system automatically **encrypts sensitive data** (like credit card numbers) before storing it in MongoDB, ensuring that even if someone gains unauthorized access to the database, they cannot read the protected information.

### The Big Picture
Imagine you're sending a valuable package through a courier service. You wouldn't just throw it in a box unprotected—you'd use a **secure safe** that only the recipient can open. Our system does exactly that for your data:

- **Before storage**: Data is locked in a "digital safe" (encrypted)
- **In the database**: Data remains locked (stays encrypted)
- **When needed**: Only authorized applications can unlock it (decrypt)

### Key Achievement
Our system uses **MongoDB Client-Side Field Level Encryption (CSFLE)**—the highest level of data protection available. Unlike traditional encryption where the database handles security, **the encryption happens on your computer before data ever reaches the database**.

---

## What Problem Does This Solve?

### The Scenario

Let's say you run an e-commerce website and store customer credit card information:

```
Database: customers collection
┌─────────────┬──────────────────────┬──────────────────┐
│ Name        │ Email                │ Credit Card      │
├─────────────┼──────────────────────┼──────────────────┤
│ John Doe    │ john@email.com       │ 4111-1111-1111-1111 │
│ Jane Smith  │ jane@email.com       │ 5500-0000-0000-0004 │
└─────────────┴──────────────────────┴──────────────────┘
```

### The Risk

Without encryption, if a hacker breaches your database:
- ❌ They see **everything** in plain text
- ❌ Credit card numbers are exposed
- ❌ Customer trust is broken
- ❌ Legal consequences (GDPR, PCI-DSS violations)

### The Solution

With our CSFLE system:

```
Database: customers collection (WITH ENCRYPTION)
┌─────────────┬──────────────────────┬──────────────────┐
│ Name        │ Email                │ Credit Card      │
├─────────────┼──────────────────────┼──────────────────┤
│ John Doe    │ john@email.com       │ [ENCRYPTED]     │
│ Jane Smith  │ jane@email.com       │ [ENCRYPTED]     │
└─────────────┴──────────────────────┴──────────────────┘
```

Even with database access:
- ✅ Names and emails visible (business needs)
- ✅ Credit cards appear as **unreadable binary data**
- ✅ Hackers cannot reverse-engineer the encryption
- ✅ Compliance requirements met

---

## Core Concepts Explained with Analogies

### 1. Encryption & Decryption

#### 🔐 The Lockbox Analogy

Think of encryption like a **high-security lockbox**:

```
┌─────────────────────────────────────────────────────────┐
│                    ENCRYPTION                            │
│                                                          │
│  Plain Text  ──────→  [LOCKBOX]  ──────→  Cipher Text  │
│  "4111-..."         (Encryption Algorithm)    "⊗⊕⊗⊕..." │
│                                                          │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                   DECRYPTION                             │
│                                                          │
│  Cipher Text ──────→  [KEY + LOCKBOX] ──→  Plain Text  │
│  "⊗⊕⊗⊕..."         (Decryption Process)     "4111-..."  │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

**Real-world example:**
- **Plain text**: Your credit card number `4111-1111-1111-1111`
- **Encrypted**: Binary data that looks like gibberish
- **Decrypted**: Back to `4111-1111-1111-1111` when your application needs it

---

### 2. Master Key vs Data Encryption Key (DEK)

#### 🗝️ The Bank Vault Analogy

Our system uses **two levels of keys**, like a bank's security system:

```
┌────────────────────────────────────────────────────────────┐
│                    MASTER KEY                               │
│                    (96 bytes)                               │
│                                                             │
│         Like the bank's VAULT KEY                           │
│         Opens the main vault where safety deposit           │
│         boxes are stored                                    │
│                                                             │
│  Location: master-key.txt (on your server)                 │
│  Purpose: Unlocks the key vault containing DEKs            │
└────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────┐
│              DATA ENCRYPTION KEYS (DEKs)                    │
│                                                             │
│         Like individual SAFETY DEPOSIT BOX KEYS            │
│         Each box (field) has its own unique key            │
│                                                             │
│  Location: MongoDB key vault (encryption.__keyVault)       │
│  Purpose: Actually encrypt/decrypt specific data fields    │
└────────────────────────────────────────────────────────────┘
```

**Why two keys?**
- **Master Key**: Rarely used, highly protected, stored securely
- **DEKs**: Used frequently, stored in database (but still encrypted by master key)

**In our system:**
- `master-key.txt` = Master Key (96 bytes of random data)
- `creditcard_dek` = DEK specifically for credit card fields
- Each field type can have its own DEK (salary_dek, bank_dek, etc.)

---

### 3. Deterministic vs Random Encryption

#### 🔢 The Fingerprint Analogy

Our system supports two encryption modes:

| Type | How It Works | Analogy | Use Case |
|------|--------------|---------|----------|
| **Deterministic** | Same input → Same encrypted output | Like a **fingerprint**—always unique and consistent | When you need to **search/query** encrypted data |
| **Random** | Same input → Different encrypted output | Like a **one-time pad**—different every time | Maximum security, no querying needed |

**Example:**

```
Deterministic Encryption:
  Input:  "4111-1111-1111-1111"
  Output: "⊗⊕⊗⊕ABC123..." (always the same)
  
  → You CAN search: "Find all cards = 4111-1111-1111-1111"

Random Encryption:
  Input:  "4111-1111-1111-1111" (first time)
  Output: "⊗⊕⊗⊕ABC123..."
  
  Input:  "4111-1111-1111-1111" (second time)
  Output: "⊕⊗⊕⊗XYZ789..." (different!)
  
  → You CANNOT search (different every time)
```

**Our current system uses Deterministic encryption** for credit cards so you can search by card number.

---

### 4. Client-Side vs Server-Side Encryption

#### 🏠 The Home Safe Analogy

| Client-Side (CSFLE) | Server-Side (Traditional) |
|---------------------|---------------------------|
| **Like keeping valuables in your HOME SAFE** | **Like giving valuables to the BANK** |
| Data encrypted BEFORE leaving your computer | Data sent to server, then encrypted |
| Database never sees plain text | Database sees plain text briefly |
| **Maximum security** | Good security |
| More complex setup | Simpler setup |

```
CLIENT-SIDE ENCRYPTION (Our System):
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   Your App   │      │   Internet   │      │   MongoDB    │
│              │      │              │      │              │
│  [Plain]     │  →   │  [Encrypted] │  →   │  [Encrypted] │
│  [Encrypt]   │      │              │      │              │
│              │      │              │      │              │
└──────────────┘      └──────────────┘      └──────────────┘
     ↑                                                    │
     │                                                    ↓
     │      ┌──────────────┐      ┌──────────────┐       │
     └──────│   Decrypted  │ ←─── │   Decrypted  │ ←─────┘
            │   (Your App) │      │   (Network)  │
            └──────────────┘      └──────────────┘

SERVER-SIDE ENCRYPTION (Traditional):
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   Your App   │      │   Internet   │      │   MongoDB    │
│              │      │              │      │              │
│  [Plain]     │  →   │  [Plain]     │  →   │  [Encrypt]   │
│              │      │              │      │  [Store]     │
│              │      │              │      │              │
└──────────────┘      └──────────────┘      └──────────────┘
```

**Key takeaway**: With CSFLE, even MongoDB itself cannot see your encrypted data!

---

## How Our System Works

### System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    YOUR APPLICATION                              │
│                                                                  │
│  ┌────────────────┐         ┌────────────────┐                 │
│  │   main.py      │         │   decrypt_data │                 │
│  │   (Encrypt)    │         │   (Decrypt)    │                 │
│  └───────┬────────┘         └───────┬────────┘                 │
│          │                          │                           │
│          └────────────┬─────────────┘                           │
│                       ↓                                         │
│  ┌──────────────────────────────────────────────────┐          │
│  │         Dynamic Encryption Engine                │          │
│  │  - Reads schema files                            │          │
│  │  - Encrypts/Decrypts based on configuration      │          │
│  │  - Manages encryption keys                       │          │
│  └──────────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                    MONGODB ATLAS (Cloud)                         │
│                                                                  │
│  ┌────────────────────────────────────────────────────┐         │
│  │  encryption.__keyVault                             │         │
│  │  - Stores encrypted Data Encryption Keys (DEKs)   │         │
│  │  - Each DEK protected by master key               │         │
│  └────────────────────────────────────────────────────┘         │
│                                                                  │
│  ┌────────────────────────────────────────────────────┐         │
│  │  secure_app.customers                              │         │
│  │  - Encrypted fields stored as binary              │         │
│  │  - Plaintext fields readable                      │         │
│  └────────────────────────────────────────────────────┘         │
└─────────────────────────────────────────────────────────────────┘
```

### The Three Pillars

Our system rests on three foundational components:

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   SCHEMA FILE   │     │   MASTER KEY    │     │   DATA FILE     │
│                 │     │                 │     │                 │
│  Defines WHAT   │     │  Unlocks the    │     │  Contains the   │
│  to encrypt     │     │  key vault      │     │  actual records │
│                 │     │                 │     │                 │
│  Example:       │     │  Location:      │     │  Example:       │
│  - creditCard   │     │  master-key.txt │     │  - John Doe     │
│  - salary       │     │                 │     │  - Jane Smith   │
│  - bankAccount  │     │  Size: 96 bytes │     │  - Bob Wilson   │
│                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

---

## Technical Architecture

### Directory Structure

```
mongoDB(CSFLE POC)/
│
├── 📁 data/                          # Configuration & Data Files
│   ├── config.json                   # MongoDB connection settings
│   ├── customers.json                # Raw customer data
│   └── customers_schema.json         # Encryption rules for customers
│
├── 📁 src/                           # Source Code
│   ├── encryption/
│   │   ├── dynamic_encryptor.py      # Schema-driven encryption engine
│   │   └── credit_card_encryptor.py  # Legacy (credit card specific)
│   │
│   ├── decryption/
│   │   ├── dynamic_decryptor.py      # Schema-driven decryption engine
│   │   └── credit_card_decryptor.py  # Legacy (credit card specific)
│   │
│   └── shared/
│       └── config.py                 # Configuration loader
│
├── 📁 scripts/                       # Utility Scripts
│   ├── generate_master_key.py        # Create master key
│   └── decrypt_data.py               # Decrypt and display data
│
├── main.py                           # Main encryption workflow
├── master-key.txt                    # Local master key (96 bytes)
├── requirements.txt                  # Python dependencies
└── README.md                         # Quick reference
```

### Component Responsibilities

| Component | Purpose | Analogy |
|-----------|---------|---------|
| **DynamicEncryptor** | Encrypts data based on schema | The **Locksmith**—locks data according to rules |
| **DynamicDecryptor** | Decrypts data based on schema | The **Keyholder**—unlocks data when authorized |
| **Schema File** | Defines which fields to encrypt | The **Blueprint**—specifies what needs protection |
| **Master Key** | Encrypts the key vault | The **Vault Key**—opens the main security layer |
| **Data Encryption Keys** | Actually encrypt/decrypt data | The **Box Keys**—open individual data containers |
| **Key Vault** | Stores encrypted DEKs in MongoDB | The **Key Cabinet**—securely holds all box keys |

---

## Step-by-Step Data Flow

### 🔒 Encryption Flow (Saving Data)

```
STEP 1: Load Configuration
┌────────────────────────────────────────────────────────────┐
│  main.py reads:                                            │
│  - customers_schema.json (what to encrypt)                │
│  - customers.json (data to encrypt)                       │
│  - master-key.txt (master key)                            │
└────────────────────────────────────────────────────────────┘
                          ↓
STEP 2: Connect to MongoDB
┌────────────────────────────────────────────────────────────┐
│  Establish connection to:                                  │
│  - MongoDB Atlas cluster                                   │
│  - Key vault namespace: encryption.__keyVault             │
└────────────────────────────────────────────────────────────┘
                          ↓
STEP 3: Get/Create Data Encryption Key
┌────────────────────────────────────────────────────────────┐
│  Check if 'creditcard_dek' exists in key vault:           │
│  - If YES: Retrieve and cache it                          │
│  - If NO: Create new DEK, store in vault (encrypted)      │
└────────────────────────────────────────────────────────────┘
                          ↓
STEP 4: Encrypt Each Document
┌────────────────────────────────────────────────────────────┐
│  For each customer record:                                 │
│  1. Read creditCard field: "4111-1111-1111-1111"          │
│  2. Encrypt using DEK: Binary(⊗⊕⊗⊕...)                    │
│  3. Replace plain text with encrypted binary              │
│  4. Leave other fields (name, email) unchanged            │
└────────────────────────────────────────────────────────────┘
                          ↓
STEP 5: Store in MongoDB
┌────────────────────────────────────────────────────────────┐
│  Insert into secure_app.customers:                         │
│  {                                                         │
│    name: "John Doe",                    ← Plaintext       │
│    email: "john@example.com",           ← Plaintext       │
│    creditCard: Binary(⊗⊕⊗⊕...)        ← ENCRYPTED        │
│  }                                                         │
└────────────────────────────────────────────────────────────┘
```

### 🔓 Decryption Flow (Reading Data)

```
STEP 1: Load Configuration
┌────────────────────────────────────────────────────────────┐
│  decrypt_data.py reads:                                    │
│  - customers_schema.json (what to decrypt)                │
│  - master-key.txt (master key)                            │
└────────────────────────────────────────────────────────────┘
                          ↓
STEP 2: Fetch Documents from MongoDB
┌────────────────────────────────────────────────────────────┐
│  Query: SELECT * FROM customers                            │
│  Returns documents with:                                   │
│  - Plaintext fields (readable)                            │
│  - Encrypted fields (binary)                              │
└────────────────────────────────────────────────────────────┘
                          ↓
STEP 3: Identify Encrypted Fields
┌────────────────────────────────────────────────────────────┐
│  Based on schema, check each field:                        │
│  - name? → Not in encrypted_fields → skip                 │
│  - email? → Not in encrypted_fields → skip                │
│  - creditCard? → In encrypted_fields → DECRYPT!           │
└────────────────────────────────────────────────────────────┘
                          ↓
STEP 4: Decrypt Using DEK
┌────────────────────────────────────────────────────────────┐
│  For creditCard field:                                     │
│  1. Retrieve DEK from cache (or key vault)                │
│  2. Use master key to unlock DEK if needed                │
│  3. Decrypt: Binary(⊗⊕⊗⊕...) → "4111-1111-1111-1111"     │
│  4. Replace binary with decrypted value                   │
└────────────────────────────────────────────────────────────┘
                          ↓
STEP 5: Display Decrypted Data
┌────────────────────────────────────────────────────────────┐
│  Output to terminal:                                       │
│  {                                                         │
│    name: "John Doe",                                       │
│    email: "john@example.com",                              │
│    creditCard: "4111-1111-1111-1111"  ← Now readable!     │
│  }                                                         │
└────────────────────────────────────────────────────────────┘
```

---

## Real-World Usage

### Quick Start Guide

#### Step 1: Generate Master Key (First Time Only)

```bash
pyenv exec python scripts/generate_master_key.py
```

**What happens:**
- Creates `master-key.txt` with 96 bytes of random data
- This key will protect all your encryption keys
- ⚠️ **Back this up securely!** Losing it = losing all data

---

#### Step 2: Configure MongoDB Connection

Edit `data/config.json`:

```json
{
  "mongodb": {
    "uri": "mongodb+srv://username:password@cluster.mongodb.net/",
    "database": "secure_app"
  },
  "encryption": {
    "kms_provider": "local",
    "master_key_path": "master-key.txt",
    "key_vault_namespace": "encryption.__keyVault"
  }
}
```

---

#### Step 3: Prepare Your Data

Create `data/customers.json`:

```json
[
  {
    "name": "John Doe",
    "email": "john@example.com",
    "creditCard": "4111-1111-1111-1111"
  },
  {
    "name": "Jane Smith",
    "email": "jane@example.com",
    "creditCard": "5500-0000-0000-0004"
  }
]
```

---

#### Step 4: Define Encryption Rules

Create `data/customers_schema.json`:

```json
{
  "name": "customers",
  "data_file": "customers.json",
  "collection": "customers",
  "encrypted_fields": [
    {
      "field": "creditCard",
      "encryption_type": "deterministic",
      "key_alt_name": "creditcard_dek"
    }
  ],
  "plaintext_fields": ["name", "email", "_id"]
}
```

**Schema explained:**
- `encrypted_fields`: Which fields to lock
- `encryption_type`: How to lock them (deterministic = searchable)
- `key_alt_name`: Which key to use (each field can have its own key)
- `plaintext_fields`: Which fields stay readable

---

#### Step 5: Encrypt and Store Data

```bash
pyenv exec python main.py customers_schema.json
```

**Output:**
```
==================================================
MongoDB CSFLE - Dynamic Encryption
==================================================

Using schema: customers_schema.json
✓ Loaded schema: customers
✓ Loaded 5 documents from customers.json

✓ Cleared existing data from customers
✓ Inserted 5 documents into customers

--- All Documents in customers ---

  ID: ObjectId('...')
  name: John Doe
  email: john@example.com
  creditCard: 4111-1111-1111-1111 (decrypted)

=== Raw Data in MongoDB: customers ===
  Document ID: ObjectId('...')
  name: John Doe (plaintext)
  email: john@example.com (plaintext)
  creditCard: Binary (ENCRYPTED)

==================================================
Complete!
==================================================
```

---

#### Step 6: Decrypt and View Data

```bash
pyenv exec python scripts/decrypt_data.py customers_schema.json
```

**Output:**
```
==================================================
MongoDB CSFLE - Dynamic Decryption
==================================================

Using schema: customers_schema.json
✓ Loaded schema: customers
✓ Collection: customers

--- Decrypted Data: customers ---

1. Document ID: ObjectId('...')
   name: John Doe
   email: john@example.com
   creditCard: 4111-1111-1111-1111

2. Document ID: ObjectId('...')
   name: Jane Smith
   email: jane@example.com
   creditCard: 5500-0000-0000-0004

==================================================
Total: 5 document(s) decrypted
==================================================
```

---

### Adding New Data Types (Example: Employees)

#### Scenario
You want to encrypt employee salary and bank account information.

#### Step 1: Create Data File

`data/employees.json`:
```json
[
  {
    "employeeId": "E001",
    "name": "John Doe",
    "email": "john@company.com",
    "salary": "75000",
    "bankAccount": "9876543210"
  },
  {
    "employeeId": "E002",
    "name": "Jane Smith",
    "email": "jane@company.com",
    "salary": "82000",
    "bankAccount": "1234567890"
  }
]
```

#### Step 2: Create Schema

`data/employees_schema.json`:
```json
{
  "name": "employees",
  "data_file": "employees.json",
  "collection": "employees",
  "encrypted_fields": [
    {
      "field": "salary",
      "encryption_type": "deterministic",
      "key_alt_name": "salary_dek"
    },
    {
      "field": "bankAccount",
      "encryption_type": "deterministic",
      "key_alt_name": "bank_dek"
    }
  ],
  "plaintext_fields": ["employeeId", "name", "email", "_id"]
}
```

#### Step 3: Run Encryption

```bash
pyenv exec python main.py employees_schema.json
```

**Result:**
- Salary encrypted with `salary_dek`
- Bank account encrypted with `bank_dek`
- Employee ID, name, email remain readable

---

## Security Best Practices

### 🛡️ Master Key Security

```
┌─────────────────────────────────────────────────────────────┐
│                    MASTER KEY SECURITY                       │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ✅ DO:                                                      │
│  • Store master-key.txt in a secure location                │
│  • Back up to encrypted storage (AWS KMS, Azure Key Vault)  │
│  • Restrict file permissions (chmod 600)                    │
│  • Add to .gitignore (never commit to version control)      │
│  • Rotate periodically (with proper key migration)          │
│                                                              │
│  ❌ DON'T:                                                   │
│  • Email or message the key                                 │
│  • Store in plain text on shared drives                     │
│  • Commit to Git (even private repos)                       │
│  • Hardcode in application code                             │
│  • Lose it (without backup = permanent data loss!)          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 🔐 Key Hierarchy Security

```
Security Levels:

┌──────────────────────────────────────────────────────────┐
│  LEVEL 1: MASTER KEY (Highest Security)                  │
│  ─────────────────────────────────────────────────────   │
│  • Stored locally on application server                  │
│  • Never transmitted over network                        │
│  • Used only to unlock DEKs                              │
│  • Backed up in multiple secure locations                │
└──────────────────────────────────────────────────────────┘
                          ↓ protects
┌──────────────────────────────────────────────────────────┐
│  LEVEL 2: DATA ENCRYPTION KEYS (High Security)           │
│  ─────────────────────────────────────────────────────   │
│  • Stored in MongoDB key vault (encrypted by master)     │
│  • Transmitted securely when needed                      │
│  • Used for actual encryption/decryption                 │
│  • One DEK per field type                                │
└──────────────────────────────────────────────────────────┘
                          ↓ protects
┌──────────────────────────────────────────────────────────┐
│  LEVEL 3: CUSTOMER DATA (Protected)                      │
│  ─────────────────────────────────────────────────────   │
│  • Stored in MongoDB (encrypted by DEKs)                 │
│  • Only decrypted by authorized application              │
│  • Remains encrypted in database                         │
│  • Compliant with PCI-DSS, GDPR, HIPAA                   │
└──────────────────────────────────────────────────────────┘
```

### Network Security

```
┌─────────────────────────────────────────────────────────────┐
│              MONGODB ATLAS NETWORK ACCESS                    │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Production Checklist:                                       │
│  □ Whitelist only specific IP addresses                     │
│  □ Use VPC peering for cloud-to-cloud                       │
│  □ Enable SSL/TLS for all connections                       │
│  □ Use strong authentication (SCRAM, LDAP, etc.)            │
│  □ Implement IP access rules                                │
│  □ Monitor connection logs                                  │
│                                                              │
│  Current Configuration:                                      │
│  • IP Whitelist: 103.181.227.250/32                         │
│  • SSL/TLS: Enabled (certifi CA bundle)                     │
│  • Authentication: Username/Password                        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Compliance Considerations

| Standard | Requirement | How CSFLE Helps |
|----------|-------------|-----------------|
| **PCI-DSS** | Encrypt cardholder data | ✅ Field-level encryption meets requirement |
| **GDPR** | Protect personal data | ✅ Encryption = pseudonymization |
| **HIPAA** | Protect health information | ✅ ePHI encryption compliant |
| **SOC 2** | Data security controls | ✅ Encryption at rest achieved |

---

## Troubleshooting Guide

### Common Issues & Solutions

#### Issue 1: MongoDB Connection Failure

**Error:**
```
pymongo.errors.ServerSelectionTimeoutError: SSL handshake failed
```

**Symptoms:**
- Cannot connect to MongoDB Atlas
- Timeout errors
- SSL/TLS handshake failures

**Solution:**
1. Go to MongoDB Atlas → Network Access
2. Add your IP address to whitelist
3. Wait 1-2 minutes for propagation
4. Verify connection string is correct

**Prevention:**
- Keep IP whitelist updated
- Use VPC peering for production

---

#### Issue 2: Module Import Errors

**Error:**
```
ModuleNotFoundError: No module named 'shared'
```

**Symptoms:**
- Python can't find configuration modules
- Works from some directories, not others

**Solution:**
The system already includes path fixes in all modules:
```python
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
```

**If error persists:**
- Ensure you're running from project root
- Check that `src/shared/config.py` exists

---

#### Issue 3: Master Key Not Found

**Error:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'master-key.txt'
```

**Symptoms:**
- Cannot encrypt or decrypt data
- Key vault access fails

**Solution:**
```bash
# Generate new master key
pyenv exec python scripts/generate_master_key.py
```

⚠️ **Warning:** If you had previous encrypted data, you'll need the original master key to decrypt it!

---

#### Issue 4: Schema File Not Found

**Error:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'data/customers_schema.json'
```

**Symptoms:**
- Cannot load encryption configuration
- Application exits immediately

**Solution:**
1. Verify schema file exists in `data/` folder
2. Check file name matches exactly
3. Ensure you're running from project root

**Quick fix:**
```bash
# List available schema files
ls data/*_schema.json

# Run with correct path
pyenv exec python main.py customers_schema.json
```

---

#### Issue 5: Cannot Decrypt Existing Data

**Error:**
```
Exception: Unable to decrypt a field at index 0
```

**Possible Causes:**
1. Wrong master key (different from encryption)
2. Corrupted encrypted data
3. Key vault mismatch

**Solution:**
1. Verify you're using the correct `master-key.txt`
2. Check that key vault contains the required DEK
3. Ensure MongoDB connection is to the correct cluster

**Prevention:**
- Always back up master key
- Document which master key encrypts which data
- Test decryption before deleting old keys

---

## Glossary

### Technical Terms Explained

| Term | Simple Definition | Real-World Analogy |
|------|-------------------|-------------------|
| **Encryption** | Scrambling data so only authorized parties can read it | Locking a message in a safe |
| **Decryption** | Unscrambling encrypted data back to readable form | Using a key to open the safe |
| **Cipher Text** | Encrypted (scrambled) data | The locked safe |
| **Plain Text** | Original, readable data | The message before locking |
| **Key** | Secret value used for encryption/decryption | Physical key to a lock |
| **Master Key** | Top-level key that protects other keys | Bank vault master key |
| **DEK** | Data Encryption Key | Key used to encrypt actual data |
| **Key Vault** | Secure storage for encryption keys | Bank's key storage room |
| **CSFLE** | Client-Side Field Level Encryption | Locking each item individually before giving to courier |
| **Deterministic Encryption** | Same input always produces same output | Fingerprint—consistent and unique |
| **Random Encryption** | Same input produces different output each time | One-time password—changes every time |
| **Binary Data** | Computer-readable format (not human-readable) | Machine code—looks like gibberish to humans |
| **Schema** | Configuration defining structure and rules | Blueprint for a building |
| **Document** | A single record in MongoDB | One row in a spreadsheet |
| **Collection** | Group of documents in MongoDB | A spreadsheet or table |
| **MongoDB Atlas** | Cloud-hosted MongoDB service | Renting database space in the cloud |
| **KMS** | Key Management Service | System for managing encryption keys |
| **PCI-DSS** | Payment Card Industry security standard | Rules for handling credit cards |
| **GDPR** | EU data protection regulation | Privacy protection law |

### Acronyms

| Acronym | Stands For | Meaning |
|---------|-----------|---------|
| **CSFLE** | Client-Side Field Level Encryption | Encryption done by your app, per field |
| **DEK** | Data Encryption Key | Key used to encrypt actual data |
| **KEK** | Key Encryption Key | Key used to encrypt other keys (Master Key) |
| **KMS** | Key Management Service | System for managing keys |
| **PCI-DSS** | Payment Card Industry Data Security Standard | Credit card security rules |
| **GDPR** | General Data Protection Regulation | EU privacy law |
| **HIPAA** | Health Insurance Portability and Accountability Act | US health data law |
| **SSL/TLS** | Secure Sockets Layer / Transport Layer Security | Secure internet connection |
| **VPC** | Virtual Private Cloud | Private network in the cloud |
| **IP** | Internet Protocol | Network address |
| **CA** | Certificate Authority | Organization that verifies SSL certificates |
| **AEAD** | Authenticated Encryption with Associated Data | Encryption algorithm type |
| **AES** | Advanced Encryption Standard | Encryption algorithm |
| **CBC** | Cipher Block Chaining | Encryption mode |
| **HMAC** | Hash-based Message Authentication Code | Data integrity check |
| **SHA** | Secure Hash Algorithm | Cryptographic hash function |

---

## Appendix: System Evolution

### Version History

#### v2.0.0 - Dynamic Schema Engine (Current)
**What Changed:**
- ✅ Schema-driven encryption (configurable via JSON)
- ✅ Works with ANY data type (not just credit cards)
- ✅ Command-line schema selection
- ✅ Generic encryption/decryption engines

**Before → After:**
```
BEFORE: Hardcoded for credit cards only
AFTER:  Configure via JSON—works with any data!
```

#### v1.0.0 - Initial Refactoring
**What Changed:**
- ✅ Separated encryption/decryption logic
- ✅ Organized into modules (src/, data/, scripts/)
- ✅ Dynamic data loading from JSON files

---

### Architecture Comparison

#### Old System (v1.0)
```
main.py → CreditCardEncryptor → MongoDB
   ↓
Only works for credit cards
```

#### New System (v2.0)
```
main.py → DynamicEncryptor → MongoDB
   ↓           ↓
   ↓      Reads schema.json
   ↓           ↓
Works for ANY data type you configure!
```

---

## Quick Reference Card

### Commands

```bash
# Generate master key (first time only)
pyenv exec python scripts/generate_master_key.py

# Encrypt and insert data
pyenv exec python main.py customers_schema.json

# Decrypt and view data
pyenv exec python scripts/decrypt_data.py customers_schema.json

# For different data types
pyenv exec python main.py employees_schema.json
pyenv exec python scripts/decrypt_data.py employees_schema.json
```

### File Locations

| File | Purpose |
|------|---------|
| `data/config.json` | MongoDB connection |
| `data/*.json` | Your data |
| `data/*_schema.json` | Encryption rules |
| `master-key.txt` | Master encryption key |
| `src/encryption/` | Encryption code |
| `src/decryption/` | Decryption code |

### Security Checklist

- [ ] Master key backed up securely
- [ ] Master key NOT in version control
- [ ] MongoDB IP whitelist configured
- [ ] SSL/TLS enabled
- [ ] Strong MongoDB password
- [ ] Regular key rotation planned
- [ ] Decryption tested before key deletion

---

## Need Help?

### Resources

- **MongoDB CSFLE Documentation**: https://www.mongodb.com/docs/manual/core/csfle/
- **PyMongo Encryption Docs**: https://pymongo.readthedocs.io/en/stable/examples/encryption.html
- **PCI-DSS Requirements**: https://www.pcisecuritystandards.org/

### Support Contacts

For issues related to this implementation, refer to the project's internal documentation or contact the development team.

---

**Document Version:** 1.0  
**Last Updated:** March 13, 2026  
**Author:** System Documentation Team
