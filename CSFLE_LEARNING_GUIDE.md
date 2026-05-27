# XUNO
## Internal Technical Documentation
## March 2026

# MongoDB Client-Side Field Level Encryption
## Proof of Concept — Learning Guide

---

**DOCUMENT DETAILS**

| Field | Value |
|-------|-------|
| **Document Type** | Learning & Knowledge Share Guide |
| **Audience** | All Staff — Technical & Non-Technical |
| **Classification** | Internal Use Only |
| **Status** | Proof of Concept |
| **Date** | March 13, 2026 |

**AUTHORED BY**

Aryan Karki  
Systems Engineer  
Xuno

---

## Quick Start — Where Should I Start?

| If You Are... | Read This First | Time Needed |
|---------------|-----------------|-------------|
| **Any Staff Member** | §1 What Is This?, §2 Why It Matters | 5 minutes |
| **Manager / Executive** | §1, §2, §7 (Security), §11 (Compliance) | 10 minutes |
| **Engineer / Developer** | §1, §3 (How It Works), §4 (Architecture), §8 (Setup) | 20 minutes |
| **Security / Compliance** | §7 (Security), §9 (Key Management), §11 (Compliance) | 15 minutes |
| **Operations / Support** | §1, §5 (Data Flow), §10 (Troubleshooting) | 15 minutes |

---

## 1. What Is This?

### The Simple Explanation

This system **locks sensitive data before it leaves our servers**. When we store customer credit card numbers, salaries, or bank account details, they are scrambled into unreadable code. MongoDB (our database) receives and stores only this scrambled data — it never sees the original values.

**The guarantee:** Even if someone steals our database or a database administrator turns malicious, they cannot read encrypted fields without a special key file that lives only on our application server.

---

### A Real Example

Imagine we store customer credit card information:

**Without This System:**
```
Database: customers
┌─────────────┬──────────────────────┬──────────────────┐
│ Name        │ Email                │ Credit Card      │
├─────────────┼──────────────────────┼──────────────────┤
│ John Doe    │ john@email.com       │ 4111-1111-1111-1111 │
│ Jane Smith  │ jane@email.com       │ 5500-0000-0000-0004 │
└─────────────┴──────────────────────┴──────────────────┘

❌ If database is breached → All card numbers exposed
```

**With This System:**
```
Database: customers (ENCRYPTED)
┌─────────────┬──────────────────────┬──────────────────┐
│ Name        │ Email                │ Credit Card      │
├─────────────┼──────────────────────┼──────────────────┤
│ John Doe    │ john@email.com       │ [ENCRYPTED]     │
│ Jane Smith  │ jane@email.com       │ [ENCRYPTED]     │
└─────────────┴──────────────────────┴──────────────────┘

✅ If database is breached → Card numbers stay protected
```

---

### What Problem Does This Solve?

| Problem | Without This System | With This System |
|---------|---------------------|------------------|
| **Database breach** | All data exposed in readable form | Encrypted fields are unreadable binary |
| **Rogue database admin** | Can read all sensitive data | Can only see encrypted values |
| **Stolen backup** | Backup contains all plain text | Backup contains scrambled data only |
| **Compliance requirements** | Manual controls, policy-only protection | Technical encryption controls in place |

---

### Key Terms (Simple Definitions)

| Term | What It Means |
|------|---------------|
| **Encryption** | Scrambling data so only someone with the key can read it |
| **Master Key** | The main key that unlocks everything. Stored as a file on our server. |
| **DEK** | Individual keys for each data type (one for credit cards, one for salaries, etc.) |
| **Key Vault** | A locked cabinet inside MongoDB holding the DEKs — locked by the master key |
| **Deterministic** | Same input = same output. Allows searching encrypted data. |
| **Random** | Same input = different output each time. Maximum security, no searching. |
| **AES-256** | Bank-grade encryption. Same standard used by governments and financial institutions. |

---

## 2. Why This Matters

### For Different People in the Company

| Role | Why This Matters to You |
|------|-------------------------|
| **Customers** | Their card numbers are protected even if we have a database incident |
| **Company** | Reduced legal exposure; stronger position for compliance discussions |
| **Engineering** | The database team genuinely cannot read sensitive fields — enforced by encryption, not just policy |
| **Security** | A database compromise alone doesn't expose sensitive data. There's a meaningful second layer. |
| **Compliance** | Technical encryption controls are in place for PCI-DSS, GDPR, HIPAA, SOC 2. Operational procedures still need to be built around them. |
| **Support / Operations** | When customers ask "Is my data safe?", we can say yes with technical proof |

---

### What Happens in Different Scenarios

| Scenario | What Actually Happens |
|----------|----------------------|
| **Someone steals the database backup** | They get scrambled binary. Without the key file on our server, there's nothing useful to read. |
| **A DB admin queries the customers collection** | They see encrypted binary for the credit card field. Name and email are still readable — as intended. |
| **Our application reads a customer record** | It fetches the encrypted data, decrypts it in memory, and returns the plain value. Nothing gets written back. |
| **The master key file is lost** | Everything encrypted becomes permanently unreadable. There's no way to recover it without a backup of the key. |
| **The master key file is stolen** | The encrypted data is exposed to whoever took it. This is why protecting that file matters so much. |

---

## 3. How the Encryption Works

### The Two-Key Model

We use two layers of keys, like a bank vault with individual safety deposit boxes:

| Key | What It Does | Where It Lives | If It's Lost |
|-----|--------------|----------------|--------------|
| **Master Key (KEK)** | Unlocks all the individual encryption keys | `master-key.txt` file on our server — **never in MongoDB** | **Catastrophic** — All encrypted data becomes permanently unreadable |
| **Data Encryption Key (DEK)** | Encrypts and decrypts individual fields (credit cards, salaries, etc.) | MongoDB key vault — stored encrypted by the master key | **Recoverable** — We can create a new DEK, but must re-encrypt all data with it |

---

### Think of It Like a Bank

```
┌─────────────────────────────────────────────────────────────┐
│                    THE BANK (MongoDB)                        │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  Vault Room                                          │    │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐             │    │
│  │  │ Box A   │  │ Box B   │  │ Box C   │  ← DEKs     │    │
│  │  │ (cards) │  │(salary) │  │ (bank)  │  (encrypted)│    │
│  │  └────┬────┘  └────┬────┘  └────┬────┘             │    │
│  │       │            │            │                   │    │
│  │       └────────────┴────────────┘                   │    │
│  │                    │                                 │    │
│  │              Master Key Required                     │    │
│  │              (We hold this, bank does not)          │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘

The bank (MongoDB) has the boxes but cannot open them.
We hold the master key separately.
Both are needed to access the contents.
```

---

### Two Encryption Modes

| Mode | How It Works | Can You Search? | Used For |
|------|--------------|-----------------|----------|
| **Deterministic** | Same value always encrypts to the same result | ✅ Yes — equality search works | `creditCard` field (we need to look up customers by card number) |
| **Random** | Same value encrypts differently each time | ❌ No — must read and decrypt to find | Salary, bank account (no search needed, maximum security) |

⚠️ **Important Note on Deterministic Encryption**

Because the same value always produces the same encrypted output, someone analyzing the database **without the key** could detect patterns. For example, if 100 records have the same encrypted value, they know those 100 records share the same underlying value — but they don't know what it is.

This is acceptable for **high-cardinality fields** (fields with many unique values) like credit card numbers, where nearly every value is different. It should **not** be used for low-cardinality fields like:
- Yes/No flags
- Status fields (Active/Inactive)
- Gender (Male/Female/Other)

---

### The Encryption Algorithm

Fields are encrypted using **AES-256-CBC with HMAC-SHA-512**. In plain terms:

- **AES-256** — The same encryption standard used by banks and governments. 256-bit key length is considered unbreakable with current technology.
- **CBC** — A method of applying the encryption that adds extra security.
- **HMAC-SHA-512** — A cryptographic signature that detects tampering. If someone modifies the encrypted data, we'll know.

**Result:** The data is both **scrambled** (unreadable without the key) and **integrity-protected** (any tampering is detectable).

---

## 4. System Architecture

### The Big Picture

```
┌─────────────────────────────────────────────────────────────┐
│                    OUR APPLICATION                           │
│                                                              │
│  ┌──────────────────┐         ┌──────────────────┐          │
│  │   Encrypt Data   │         │  Decrypt Data    │          │
│  └────────┬─────────┘         └────────┬─────────┘          │
│           │                            │                     │
│           └────────────┬───────────────┘                     │
│                        ↓                                     │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         Encryption Engine                             │   │
│  │  - Reads rules from schema files                     │   │
│  │  - Encrypts/decrypts based on those rules            │   │
│  │  - Manages keys in memory                            │   │
│  └──────────────────────────────────────────────────────┘   │
│                        │                                     │
│                        ↓                                     │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  master-key.txt (96 bytes of random data)            │   │
│  │  - Read when application starts                      │   │
│  │  - Used to unlock encryption keys                    │   │
│  │  - Never sent to MongoDB                             │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ Secure Internet Connection (TLS)
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    MONGODB ATLAS (Cloud)                     │
│                                                              │
│  ┌────────────────────────────────────────────────────┐     │
│  │  encryption.__keyVault                             │     │
│  │  - Stores encryption keys, each locked by master   │     │
│  │  - One key per data type (creditcard_dek, etc.)   │     │
│  └────────────────────────────────────────────────────┘     │
│                                                              │
│  ┌────────────────────────────────────────────────────┐     │
│  │  secure_app.customers                              │     │
│  │  - Encrypted fields: Scrambled binary data         │     │
│  │  - Plaintext fields: Normal readable data          │     │
│  └────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

---

### What Each Part Does

| Component | What It Does | Status |
|-----------|--------------|--------|
| **Encryption Engine** | Encrypts data based on schema rules | ✅ Working |
| **Decryption Engine** | Decrypts data based on schema rules | ✅ Working |
| **Schema Files** | Define which fields to encrypt | ✅ Working |
| **Master Key** | 96-byte key that unlocks everything | ✅ Generated locally |
| **Key Vault** | Stores encrypted DEKs in MongoDB | ✅ Working |
| **Configuration** | MongoDB connection + encryption settings | ✅ Working |

---

### Project Structure

```
mongoDB(CSFLE POC)/
│
├── data/                          # Configuration & Data Files
│   ├── config.example.json        # Safe MongoDB connection template
│   ├── config.local.example.json  # Safe local MongoDB template
│   ├── config.json                # Local private config (ignored by Git)
│   ├── customers.json             # Sample customer data
│   └── customers_schema.json      # Rules for which fields to encrypt
│
├── src/                           # Source Code
│   ├── encryption/                # Encrypts data
│   ├── decryption/                # Decrypts data
│   └── shared/                    # Configuration
│
├── scripts/                       # Utility Scripts
│   ├── generate_master_key.py     # Create master key
│   └── decrypt_data.py            # Decrypt and display data
│
├── main.py                        # Main program
├── master-key.txt                 # Local private master key — PROTECT THIS
├── requirements.txt               # Python libraries needed
└── .gitignore                     # Excludes secrets and local artifacts
```

---

## 5. Data Flow

### Writing Data (Encryption)

When data is written, encryption happens **on our servers** before anything is sent to MongoDB.

| Step | What Happens | Who Does It |
|------|--------------|-------------|
| **1. Load** | Schema file and master key are read from disk | Application startup |
| **2. Connect** | A secure encrypted connection is opened to MongoDB Atlas | Application → Atlas |
| **3. Get Key** | The DEK is fetched from the key vault and unlocked in memory using the master key | Application ↔ Key Vault |
| **4. Encrypt** | Each field listed as encrypted is replaced with scrambled data | Application (on our server) |
| **5. Store** | The transformed document is written to MongoDB. Sensitive fields are already encrypted. | Application → MongoDB |

**Key Point:** MongoDB never sees the unencrypted values. It only receives and stores the scrambled output.

---

### Reading Data (Decryption)

When data is read, MongoDB returns the encrypted values. Decryption happens **in our application's memory**.

| Step | What Happens |
|------|--------------|
| **1. Fetch** | Documents are retrieved from MongoDB. Encrypted fields arrive as binary data (scrambled). |
| **2. Identify** | The schema file is consulted to determine which fields need decrypting. |
| **3. Decrypt** | The DEK (unlocked by the master key) is applied. Plain text is restored in memory. |
| **4. Return** | The plain text value is returned to the caller. It is never written back to the database. |

ℹ️ **Key Point for Non-Technical Readers**

At no point does MongoDB hold or process the unencrypted values. The database is a storage cabinet that can only see locked boxes. Only our application, with the master key, can open them.

---

### Visual Flow

```
WITHOUT ENCRYPTION:
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   Your App   │      │   Internet   │      │   MongoDB    │
│              │      │              │      │              │
│  "4111-..."  │  →   │  "4111-..."  │  →   │  "4111-..."  │
│              │      │              │      │              │
└──────────────┘      └──────────────┘      └──────────────┘
    Plain text              Plain text           Plain text
    ❌ Hacker can read at any point

WITH CSFLE:
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   Your App   │      │   Internet   │      │   MongoDB    │
│              │      │              │      │              │
│  "4111-..."  │  →   │  "⊗⊕⊗⊕..."   │  →   │  "⊗⊕⊗⊕..."   │
│  [Encrypt]   │      │  [Encrypted] │      │  [Encrypted] │
│              │      │              │      │              │
└──────────────┘      └──────────────┘      └──────────────┘
    Plain text           Scrambled            Scrambled
    ↓                                          ❌ Useless to hacker
    ✅ Only we can decrypt
```

---

## 6. Configuration

### MongoDB Connection (`data/config.json`)

```json
{
  "mongodb": {
    "uri": "mongodb+srv://<user>:<password>@cluster.mongodb.net/",
    "database": "secure_app"
  },
  "encryption": {
    "kms_provider": "local",
    "master_key_path": "master-key.txt",
    "key_vault_namespace": "encryption.__keyVault"
  }
}
```

| Property | What It Means |
|----------|---------------|
| `mongodb.uri` | MongoDB Atlas connection string (includes username and password) |
| `mongodb.database` | Target database name |
| `encryption.kms_provider` | Key management provider (`local` = file-based on our server) |
| `encryption.master_key_path` | Path to the master key file |
| `encryption.key_vault_namespace` | MongoDB location for storing encryption keys |

⚠️ **Credentials Warning**

The MongoDB URI in `config.json` contains the database username and password in plain text. For production use, replace this with environment variables or a secret manager. Never commit `config.json` with real credentials to version control.

---

### Schema File (One Per Collection)

One schema file per collection tells the engine which fields to encrypt, which key to use, and which fields to leave as plain text.

```json
{
  "name": "customers",
  "data_file": "customers.json",
  "collection": "customers",
  "encrypted_fields": [
    { "field": "creditCard", "encryption_type": "deterministic", "key_alt_name": "creditcard_dek" }
  ],
  "plaintext_fields": ["name", "email", "_id"]
}
```

| Property | What It Means |
|----------|---------------|
| `name` | Human-readable name for this data type |
| `data_file` | JSON file containing the actual records |
| `collection` | MongoDB collection name |
| `encrypted_fields` | List of fields to encrypt |
| `encrypted_fields[].field` | The document field to protect (e.g., `creditCard`) |
| `encrypted_fields[].encryption_type` | `"deterministic"` = searchable. `"random"` = maximum security, not searchable |
| `encrypted_fields[].key_alt_name` | Which encryption key to use. Use one key per field type. |
| `plaintext_fields` | Fields stored as plain text. List every plain field explicitly. |

---

## 7. Security & Threats

### What This System Protects Against

| Threat | Severity | Protection | Status |
|--------|----------|------------|--------|
| **Database breach or stolen credentials** | Critical | Encrypted fields are unreadable without the master key | ✅ Fully protected |
| **Malicious database administrator** | High | Admin sees scrambled data only; cannot read protected fields | ⚠️ Protected only if master key file is separately access-controlled |
| **Master key file stolen** | Critical | No protection at the key layer | ❌ Single point of failure — local file with no hardware protection |
| **Master key file lost** | Critical | No recovery possible | ❌ No automated backup — manual procedure only |
| **Network interception** | Medium | Secure connection (TLS); data encrypted before leaving our server | ✅ Fully protected |
| **Pattern analysis** | Medium | Only deterministic mode used; applied to high-cardinality fields (credit cards) | ⚠️ Partially protected — acceptable for credit card numbers |
| **Backup file stolen** | Medium | Backups contain scrambled data only | ✅ Fully protected |

---

### Known Security Gaps

1. **Master key is a local file** — No hardware security module or managed key service protection
2. **No key rotation** — Keys never change; compromised keys cannot be rotated without manual re-encryption
3. **No audit logging** — Key vault access is not monitored or logged
4. **No environment separation** — Same master key structure used for all environments (dev, staging, production)
5. **No automated backup** — Master key backup is a manual operational procedure

---

## 8. Setup & Usage

### Initial Setup

#### Step 1 — Generate the Master Key

```bash
pyenv exec python scripts/generate_master_key.py
```

**What happens:**
- Creates `master-key.txt` in the project root
- The file contains 96 bytes of random data
- Prompts before overwriting an existing file

⚠️ **Backup Immediately**

This script does **not** back up the key. As soon as it is generated, copy `master-key.txt` to a secure offline location (encrypted USB drive, password manager, or secret store). Loss of this file means permanent loss of all encrypted data.

---

#### Step 2 — Configure the Database Connection

Edit `data/config.json` with your MongoDB Atlas URI and database name.

---

#### Step 3 — Prepare Data and Schema Files

Create your data file (e.g., `data/customers.json`) with the records to encrypt.

Create a matching schema file (e.g., `data/customers_schema.json`) listing which fields to encrypt.

---

#### Step 4 — Encrypt and Insert Data

```bash
pyenv exec python main.py customers_schema.json
```

The engine reads the schema, encrypts declared fields, and inserts the documents into MongoDB. It also displays the stored result so you can confirm the encrypted fields appear as scrambled binary.

---

#### Step 5 — Verify Decryption

```bash
pyenv exec python scripts/decrypt_data.py customers_schema.json
```

Reads the collection, decrypts all encrypted fields, and displays the plain text values. Run this after every insert to confirm the data is recoverable.

---

### Command Reference

| Command | Purpose | When to Use |
|---------|---------|-------------|
| `pyenv exec python scripts/generate_master_key.py` | Create 96-byte master key | Once per environment, on first setup |
| `pyenv exec python main.py <schema>.json` | Encrypt and insert records | Initial data load or re-encryption |
| `pyenv exec python scripts/decrypt_data.py <schema>.json` | Decrypt and display records | Verification, debugging, auditing |

---

### Adding a New Encrypted Collection

1. Create `data/<name>.json` with your records
2. Create `data/<name>_schema.json` listing encrypted fields and plaintext fields
3. Run: `pyenv exec python main.py <name>_schema.json`
4. Verify: `pyenv exec python scripts/decrypt_data.py <name>_schema.json`

**No code changes are needed.** The engine reads the schema at runtime.

---

## 9. Key Management

### Current State

| Aspect | Current Implementation |
|--------|------------------------|
| **Master key storage** | Local file (`master-key.txt`) — no hardware protection |
| **Master key size** | 96 bytes (768 bits) |
| **DEK storage** | MongoDB `encryption.__keyVault`, each DEK encrypted by master key |
| **DEK caching** | In-memory per application session |
| **Key rotation** | ❌ Not implemented — keys are static |
| **Automated backup** | ❌ Not implemented — manual procedure required |
| **Environment separation** | ❌ Not implemented — single key structure |

---

### ⚠️ Manual Backup Required

Because automated backup is not implemented, you **must** manually:

1. Copy `master-key.txt` to an encrypted backup location (e.g., encrypted USB drive, password-protected archive)
2. Store the backup separately from the application server
3. Verify backup integrity by testing decryption with the backed-up key
4. Document the backup location in a secure password manager

⚠️ **Warning:** Loss of `master-key.txt` = permanent loss of access to all encrypted data. MongoDB cannot help recover the key.

---

### Do and Do Not

| Do | Do Not |
|----|--------|
| ✅ Set file permissions: `chmod 600 master-key.txt` | ❌ Commit the key file to Git — public or private repository |
| ✅ Back up to encrypted storage immediately after generation | ❌ Store in plain text on a shared drive or cloud folder |
| ✅ Add `master-key.txt` to `.gitignore` before your first commit | ❌ Send via email, Slack, or any messaging platform |
| ✅ Use a separate master key for each environment | ❌ Hardcode the file path or contents in application code |
| ✅ Test backup recovery before going live | ❌ Use the same key across development, staging, and production |

---

## 10. Troubleshooting

| Error or Symptom | Most Likely Cause | What to Do |
|------------------|-------------------|------------|
| `ServerSelectionTimeoutError` or SSL handshake failed | Application IP not in the MongoDB Atlas Network Access allowlist | Go to Atlas → Security → Network Access and add the current IP. Wait 1–2 minutes. |
| `ModuleNotFoundError: No module named 'shared'` | Script was run from inside a subdirectory | Run all commands from the project root folder. |
| `FileNotFoundError: master-key.txt` | Key file is missing or the working directory is wrong | Restore from backup. Do not regenerate if encrypted data exists — a new key cannot decrypt old data. |
| `FileNotFoundError: *_schema.json` | The filename passed on the command line does not match the actual file | Run `ls data/*_schema.json` and check the exact filename. |
| `Unable to decrypt field at index 0` | The master key does not match the one used during encryption | Restore the original `master-key.txt` and confirm the connection points to the same Atlas cluster. |
| Key vault returns empty | A DEK was deleted or the key vault collection is missing | Restore from an Atlas snapshot. Do not create a new DEK — it cannot decrypt existing records. |

---

## 11. Compliance

### What This POC Provides

| Standard | Requirement | How Addressed |
|----------|-------------|---------------|
| **PCI-DSS Req. 3.5** (Credit Card Protection) | AES-256 field-level encryption on credit card numbers | ✅ Technical control implemented |
| **GDPR Art. 32** (EU Data Protection) | Field-level encryption qualifies as pseudonymisation | ✅ Technical control implemented |
| **HIPAA Security Rule** (US Healthcare Data) | Encryption at rest for any healthcare fields added to the schema | ✅ Technical control implemented |
| **SOC 2 CC6** (Security Controls) | Cryptographic access control with documented configuration | ✅ Technical control implemented |

---

### What Is Still Missing

| Standard | Gap |
|----------|-----|
| **PCI-DSS** | Key rotation procedures, audit logging, formal key management policy |
| **GDPR** | Data subject access request handling, breach notification procedures |
| **HIPAA** | Business Associate Agreements, access logging, formal risk assessment |
| **SOC 2** | Change management, incident response procedures, third-party audit |

---

⚠️ **Important**

This POC demonstrates **technical controls**, not operational compliance. Achieving certification under any of these standards also requires:
- Organisational controls (policies, procedures)
- Documented processes
- In some cases, a formal audit by an accredited assessor

**Consult your security and compliance teams before using this in production.**

---

## 12. Disaster Recovery

### Backup Status

| Asset | How It Is Backed Up | Frequency | Status |
|-------|---------------------|-----------|--------|
| `master-key.txt` | Manual copy to encrypted storage | After creation + after any rotation | ⚠️ Manual — not automated |
| Key vault DEKs | Included in MongoDB Atlas automated snapshots | Daily (Atlas backup policy) | ✅ Automatic |
| Schema files | Version-controlled in Git | On every change | ✅ Automatic |
| Application code | Version-controlled in Git | On every commit | ✅ Automatic |

---

### Recovery Scenarios

#### Scenario A — Database Corrupted or Deleted

1. Restore the MongoDB Atlas cluster from the nearest clean snapshot
2. Confirm `master-key.txt` is present on the application server
3. Run `decrypt_data.py` on a sample collection to verify data integrity

**Recovery Time:** Minutes (depending on Atlas snapshot restore time)

---

#### Scenario B — Master Key File Lost

1. Retrieve `master-key.txt` from your encrypted backup
2. Restore it to the application server with: `chmod 600 master-key.txt`
3. Run `decrypt_data.py` to confirm decryption works with the restored key

⚠️ **If No Backup Exists:**

The encrypted data is permanently and irrecoverably lost. MongoDB cannot assist with key recovery. GDPR and other regulations may require notifying affected individuals. Initiate your incident response process immediately.

**Recovery Time:** Hours to permanent (depending on backup availability)

---

#### Scenario C — Key Vault Collection Corrupted

1. Restore MongoDB Atlas from the nearest clean snapshot (includes the key vault)
2. Confirm the master key can decrypt the restored DEKs by running `decrypt_data.py`
3. If the snapshot is older than the last DEK creation, some keys may be missing. Do not regenerate — contact the engineering team.

**Recovery Time:** Minutes to hours

---

## 13. What Comes Next (Roadmap)

### Phase 1 — Required Before Production

| Item | Why It Matters |
|------|----------------|
| Migrate master key to AWS KMS or HashiCorp Vault | Removes the single-file risk. Keys gain hardware-level protection and access logging. |
| Implement key rotation using `rewrapManyDataKey()` | Limits exposure window if a key is ever compromised without detection. |
| Enable Atlas audit logging on `encryption.__keyVault` | Creates a record of who accessed which key and when. |
| Add per-environment master keys (dev / staging / prod) | Prevents a compromised dev key from affecting production data. |
| Enforce `chmod 600` on `master-key.txt` in setup scripts | Reduces risk of accidental over-permissioning. |

---

### Phase 2 — Monitoring & Alerting

| Item | Why It Matters |
|------|----------------|
| Log all decrypt operations with timestamp, collection, and field name | Enables anomaly detection without exposing values. |
| Alert on > 3 decryption failures within 5 minutes | Early signal of a key mismatch or attack. |
| Alert on key vault reads from unexpected IPs | Detects unauthorised access attempts to the key store. |
| Encryption / decryption metrics dashboard | Operational visibility for on-call engineers. |

---

### Phase 3 — Production Readiness

| Item | Why It Matters |
|------|----------------|
| Automated master key backup with verified restore test | Eliminates the manual backup gap. |
| Formal key rotation schedule (annual for KEK, 12–18 months for DEK) | Meets PCI-DSS and general best practice. |
| Incident response runbook for key compromise or loss | Reduces response time and limits damage. |
| Compliance audit preparation (PCI-DSS, SOC 2) | Required before handling production cardholder data. |

---

## 14. Quick Reference

### Commands

| Command | Purpose |
|---------|---------|
| `pyenv exec python scripts/generate_master_key.py` | Generate 96-byte master key (one-time per environment) |
| `pyenv exec python main.py customers_schema.json` | Encrypt and insert data from schema |
| `pyenv exec python scripts/decrypt_data.py customers_schema.json` | Decrypt and verify data from schema |

---

### File Locations

| File | Purpose |
|------|---------|
| `master-key.txt` | 96-byte local master key — **NEVER commit to Git** |
| `data/config.json` | Local MongoDB connection + encryption settings — **NEVER commit real credentials** |
| `data/config.example.json` | Safe Atlas-style config template |
| `data/config.local.example.json` | Safe local MongoDB config template |
| `data/customers_schema.json` | Encryption rules for customers collection |
| `data/customers.json` | Source data for encryption |
| `src/encryption/dynamic_encryptor.py` | Encryption engine |
| `src/decryption/dynamic_decryptor.py` | Decryption engine |

---

### Pre-Deployment Checklist (POC)

- [ ] Master key generated and manually backed up
- [x] `master-key.txt` added to `.gitignore`
- [ ] Atlas IP allowlist restricted to application server IPs
- [ ] Schema encryption modes reviewed (deterministic vs random)
- [ ] Decryption tested against live data
- [ ] MongoDB connection verified with TLS

---

## 15. Glossary

| Term | What It Means |
|------|---------------|
| **AES-256-CBC** | The encryption algorithm used to scramble each field. 256-bit key length; considered unbreakable by current standards. Same standard used by banks and governments. |
| **AEAD** | Authenticated Encryption with Associated Data. Means the data is both scrambled and tamper-proof. |
| **BSON Binary Subtype 6** | The format MongoDB uses internally to store encrypted values. |
| **Cipher text** | The scrambled, unreadable output of encryption. Cannot be read without the correct key. |
| **CSFLE** | Client-Side Field Level Encryption. Encryption that happens in our application, not in the database. |
| **DEK (Data Encryption Key)** | The key that actually locks/unlocks your data. Like a safety deposit box key. Stored in MongoDB but encrypted — so MongoDB can't use it without the master key. |
| **Deterministic encryption** | A mode where the same value always encrypts to the same result. Allows searching (like "find all customers with this card number"). |
| **Envelope encryption** | A pattern where the DEK is encrypted by the master key. Separates key usage from key storage. |
| **HMAC-SHA-512** | A cryptographic signature attached to each encrypted value. Detects tampering. |
| **KEK (Key Encryption Key)** | The master key. Its only job is to protect the DEKs. |
| **Key rotation** | Replacing an active key with a new one and re-encrypting the protected data. |
| **Key vault** | The MongoDB collection (`encryption.__keyVault`) that stores encrypted DEKs. |
| **KMS (Key Management Service)** | An external system like AWS KMS that stores and manages keys with hardware protection. |
| **Plain text** | The original, readable value before encryption. |
| **Random encryption** | A mode where the same value encrypts to a different result each time. Maximum confidentiality; not searchable. |
| **Schema file** | A JSON configuration file that declares which fields to encrypt, with which key, and in which mode. |
| **TLS** | Transport Layer Security. Encrypts the connection between our application and MongoDB Atlas. |

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | March 13, 2026 | Aryan Karki | Initial POC documentation |

---

**Built by Aryan Karki @ Xuno**  
*Internal use only. Do not distribute externally.*
