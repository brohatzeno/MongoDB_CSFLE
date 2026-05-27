# XUNO
## Internal Technical Documentation
## March 2026

# MongoDB Client-Side Field Level Encryption
## Proof of Concept — Implementation Guide

---

**DOCUMENT DETAILS**

| Field | Value |
|-------|-------|
| **Document Type** | Proof of Concept Implementation Guide |
| **Audience** | Engineering, Security, Compliance, Management |
| **Classification** | Internal Use Only |
| **Status** | POC — Not Production Ready |
| **Date** | March 13, 2026 |

**AUTHORED BY**

Aryan Karki  
Systems Engineer  
Xuno

---

## Quick Navigation

| If You Are... | Start Here | Time Required |
|---------------|------------|---------------|
| Executive / Manager | §1 Executive Summary | 5 minutes |
| Security / Compliance | §1 + §7 + §11 | 15 minutes |
| Engineer / Developer | §1 + §4 + §5 + §8 | 30 minutes |
| Operations / DevOps | §1 + §8 + §9 + §10 | 20 minutes |
| All Readers | §17 Glossary | As needed |

---

## 1. Executive Summary

### 1.1 In Plain Terms

This system **encrypts sensitive data before it leaves our servers**. When customer credit card numbers, salaries, or bank account details are stored, they are scrambled into unreadable code. MongoDB receives and stores only this scrambled data — it never sees the original values.

**The guarantee:** Even if someone steals our database or a database administrator turns malicious, they cannot read encrypted fields without the master key file stored separately on our application server.

---

### 1.2 The Problem

```
WITHOUT PROTECTION:
Database Breach → All data exposed → Customer cards stolen → Legal liability + Brand damage
```

```
WITH THIS SYSTEM:
Database Breach → Scrambled data only → Useless without key → Customers protected
```

---

### 1.3 How It Works (Simple Version)

Think of a bank vault with safety deposit boxes:

| Component | Bank Analogy | Our System |
|-----------|--------------|------------|
| **MongoDB** | The bank building | Stores everything but cannot open boxes |
| **Key Vault** | Locked cabinet inside vault | Holds individual encryption keys (DEKs) |
| **Master Key** | Vault master key | `master-key.txt` file on our server |
| **DEK** | Individual box key | Encrypts one type of data (cards, salaries, etc.) |
| **Our Application** | Bank customer with key | Only entity that can unlock and read data |

**The security model:** MongoDB has the locked boxes. We hold the key. Both are needed to access contents.

---

### 1.4 What Works Today

| Component | Status | Description |
|-----------|--------|-------------|
| Encryption engine | ✅ Working | Encrypts data before sending to MongoDB |
| Decryption engine | ✅ Working | Decrypts data when reading from MongoDB |
| Schema configuration | ✅ Working | JSON files define which fields to protect |
| Master key generation | ✅ Working | Creates 96-byte random key |
| Key management | ✅ Working | DEKs stored encrypted in MongoDB |
| Searchable encryption | ✅ Working | Can query encrypted credit card numbers |

---

### 1.5 What Does NOT Work Yet

| Gap | Risk | Production Impact |
|-----|------|-------------------|
| No key rotation | Medium | Cannot automatically replace compromised keys |
| No audit logging | Medium | Cannot detect unauthorized access attempts |
| No secret store | High | Master key is a plain file, not hardware-protected |
| No environment separation | Medium | Same key structure for dev/staging/production |
| No automated backup | High | Manual backup process — human error risk |
| Not compliance-certified | Medium | Has technology, lacks procedures and audits |

---

### 1.6 Real-World Scenarios

| Scenario | Outcome |
|----------|---------|
| **Database stolen** | Attacker gets scrambled binary. Cannot read credit cards without master key. |
| **DB admin queries data** | Sees encrypted values for protected fields. Name and email remain visible. |
| **Application reads record** | Fetches encrypted data, decrypts in memory using master key, returns plain text. |
| **Master key lost** | **CRITICAL** — All encrypted data permanently inaccessible. No recovery possible. |
| **Master key stolen** | **CRITICAL** — All encrypted data exposed. Attacker can decrypt everything. |

---

### 1.7 Key Terms (Plain English)

| Term | Simple Meaning |
|------|----------------|
| **Encryption** | Scrambling data so only someone with the key can read it |
| **Master Key** | The main key that unlocks everything. Stored as a file on our server. |
| **DEK** | Individual keys for each data type (one for credit cards, one for salaries, etc.) |
| **Key Vault** | A locked cabinet inside MongoDB holding the DEKs — locked by the master key |
| **Deterministic** | Same input = same output. Allows searching encrypted data. |
| **Random** | Same input = different output each time. Maximum security, no searching. |
| **AES-256** | Bank-grade encryption. Same standard used by governments and financial institutions. |

---

## 2. System Overview

### 2.1 Core Security Principle

**MongoDB is treated as untrusted storage.**

A database administrator with full cluster access, or an attacker who steals a complete database backup, **cannot read encrypted fields** without the master key file from our application server.

---

### 2.2 The Two-Key Model

| Key | Purpose | Location | If Lost |
|-----|---------|----------|---------|
| **Master Key (KEK)** | Unlocks all encryption keys | `master-key.txt` on our server — never in MongoDB | **Catastrophic** — All data permanently locked |
| **Data Encryption Key (DEK)** | Encrypts individual fields | MongoDB key vault — stored encrypted by master key | **Recoverable** — Create new key, re-encrypt data |

---

### 2.3 Encryption Modes

| Mode | Behavior | Searchable? | Use Case |
|------|----------|-------------|----------|
| **Deterministic** | Same value → same encrypted result | ✅ Yes | Credit card numbers (need to search) |
| **Random** | Same value → different encrypted result | ❌ No | Salaries, bank accounts (no search needed) |

⚠️ **Note:** Deterministic encryption reveals patterns. If 100 records have the same encrypted value, an observer knows they share the same underlying value (but not what it is). Acceptable for high-cardinality fields like credit cards. Avoid for Yes/No flags or status fields.

---

### 2.4 Current Scope

```
mongoDB(CSFLE POC)/
│
├── data/                          # Configuration & Data
│   ├── config.example.json        # Safe MongoDB connection template
│   ├── config.local.example.json  # Safe local MongoDB template
│   ├── config.json                # Local private config (ignored by Git)
│   ├── customers.json             # Sample data
│   └── customers_schema.json      # Encryption rules
│
├── src/                           # Source Code
│   ├── encryption/                # Encrypts data
│   ├── decryption/                # Decrypts data
│   └── shared/                    # Configuration
│
├── scripts/                       # Utilities
│   ├── generate_master_key.py     # Create master key
│   └── decrypt_data.py            # Verify decryption
│
├── main.py                        # Main program
├── master-key.txt                 # Local private master key (ignored by Git)
└── .gitignore                     # Excludes secrets and local artifacts
```

---

## 3. Architecture

### 3.1 Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER                         │
│                                                              │
│  ┌──────────────┐              ┌──────────────┐             │
│  │   main.py    │              │decrypt_data.py│             │
│  │  (Encrypt)   │              │  (Decrypt)   │             │
│  └──────┬───────┘              └──────┬───────┘             │
│         │                             │                      │
│         └─────────────┬───────────────┘                      │
│                       ↓                                      │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         Dynamic Encryption Engine                     │   │
│  │  - Reads schema rules                                 │   │
│  │  - Encrypts/decrypts fields                           │   │
│  │  - Caches keys in memory                              │   │
│  └──────────────────────────────────────────────────────┘   │
│                       │                                      │
│                       ↓                                      │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  master-key.txt (96 bytes)                           │   │
│  │  - Read at startup                                    │   │
│  │  - Never sent to MongoDB                              │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ TLS (Secure Connection)
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    MONGODB ATLAS                             │
│                                                              │
│  ┌────────────────────────────────────────────────────┐     │
│  │  encryption.__keyVault                             │     │
│  │  - DEKs stored encrypted by master key             │     │
│  └────────────────────────────────────────────────────┘     │
│                                                              │
│  ┌────────────────────────────────────────────────────┐     │
│  │  secure_app.customers                              │     │
│  │  - Encrypted fields: Binary (scrambled)            │     │
│  │  - Plaintext fields: Normal data                   │     │
│  └────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

---

### 3.2 Component Responsibilities

| Component | Purpose | Status |
|-----------|---------|--------|
| `DynamicEncryptor` | Encrypts data based on schema | ✅ Implemented |
| `DynamicDecryptor` | Decrypts data based on schema | ✅ Implemented |
| Schema files | Define which fields to encrypt | ✅ Implemented |
| `master-key.txt` | 96-byte local master key | ✅ Generated locally, ignored by Git |
| Key vault | Stores encrypted DEKs | ✅ Created on first use |
| `config.json` | MongoDB + encryption settings | ✅ Local private file, ignored by Git |

---

## 4. Data Flow

### 4.1 Writing Data (Encryption)

| Step | Action | Performed By |
|------|--------|--------------|
| 1 | Load schema, data, and master key from disk | Application |
| 2 | Establish secure TLS connection to MongoDB | Application → Atlas |
| 3 | Fetch DEK from key vault, decrypt using master key | Application ↔ Key Vault |
| 4 | Replace each encrypted field with AES-256 ciphertext | Application |
| 5 | Write transformed document to MongoDB | Application → MongoDB |

**Key point:** MongoDB never sees unencrypted values.

---

### 4.2 Reading Data (Decryption)

| Step | Action |
|------|--------|
| 1 | Fetch documents from MongoDB (encrypted fields are binary) |
| 2 | Consult schema to identify which fields need decryption |
| 3 | Apply DEK (unlocked by master key) to restore plaintext |
| 4 | Return plaintext to caller — never written back to database |

---

### 4.3 Visual Flow

```
WITHOUT ENCRYPTION:
┌──────────┐    ┌──────────┐    ┌──────────┐
│   App    │    │ Network  │    │ MongoDB  │
│ "4111"   │ →  │ "4111"   │ →  │ "4111"   │
└──────────┘    └──────────┘    └──────────┘
   ❌ Exposed       ❌ Exposed       ❌ Exposed

WITH CSFLE:
┌──────────┐    ┌──────────┐    ┌──────────┐
│   App    │    │ Network  │    │ MongoDB  │
│ "4111"   │ →  │ "⊗⊕⊗"    │ →  │ "⊗⊕⊗"    │
│ [Encrypt]│    │ [Secure] │    │ [Stored] │
└──────────┘    └──────────┘    └──────────┘
   ✅ Protected     ✅ Protected     ✅ Protected
```

---

## 5. Configuration

### 5.1 MongoDB Connection (`data/config.json`)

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

⚠️ **Warning:** Credentials are plaintext. Use environment variables in production.

---

### 5.2 Schema File (`data/customers_schema.json`)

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

| Property | Meaning |
|----------|---------|
| `encrypted_fields[].field` | Which field to protect |
| `encrypted_fields[].encryption_type` | `deterministic` (searchable) or `random` (max security) |
| `encrypted_fields[].key_alt_name` | Which encryption key to use |
| `plaintext_fields` | Fields stored as-is |

---

## 6. Threat Model

| Threat | Severity | Protection | Gap |
|--------|----------|------------|-----|
| Database breach | Critical | Encrypted fields unreadable | ✅ Mitigated |
| Malicious DB admin | High | Admin sees ciphertext only | ⚠️ Requires master key protection |
| Master key stolen | Critical | None | ❌ Single point of failure |
| Master key lost | Critical | None | ❌ No automated backup |
| Network interception | Medium | TLS + pre-encryption | ✅ Mitigated |
| Pattern analysis | Medium | High-cardinality fields only | ⚠️ Partially mitigated |
| Backup theft | Medium | Backups contain ciphertext | ✅ Mitigated |

---

## 7. Access Control

| Who | Database Access | Master Key | Can Read Encrypted? |
|-----|-----------------|------------|---------------------|
| Application | Yes | Yes | ✅ Yes (intended) |
| MongoDB admin | Yes (full) | No | ❌ No |
| Read-only user | Yes (read) | No | ❌ No |
| Attacker (DB only) | Yes | No | ❌ No |
| Attacker (DB + Key) | Yes | Yes | ✅ Yes (critical failure) |

---

## 8. Operations

### 8.1 Initial Setup

**Step 1 — Generate Master Key**
```bash
pyenv exec python scripts/generate_master_key.py
```
⚠️ **Backup immediately** — Script does not backup. Copy `master-key.txt` to secure location.

**Step 2 — Configure Database**
Edit `data/config.json` with MongoDB Atlas URI.

**Step 3 — Prepare Data and Schema**
Create data file and matching schema file in `data/`.

**Step 4 — Encrypt and Insert**
```bash
pyenv exec python main.py customers_schema.json
```

**Step 5 — Verify**
```bash
pyenv exec python scripts/decrypt_data.py customers_schema.json
```

---

### 8.2 Command Reference

| Command | Purpose |
|---------|---------|
| `pyenv exec python scripts/generate_master_key.py` | Create master key (once per environment) |
| `pyenv exec python main.py <schema>.json` | Encrypt and insert data |
| `pyenv exec python scripts/decrypt_data.py <schema>.json` | Decrypt and verify data |

---

### 8.3 Key Management Rules

| Do | Don't |
|----|-------|
| ✅ `chmod 600 master-key.txt` | ❌ Commit to Git |
| ✅ Backup to encrypted storage | ❌ Store on shared drives |
| ✅ Add to `.gitignore` | ❌ Send via email/Slack |
| ✅ Separate keys per environment | ❌ Hardcode in application |
| ✅ Test backup recovery | ❌ Use same key everywhere |

---

## 9. Disaster Recovery

### 9.1 Backup Status

| Asset | Backup Method | Frequency | Status |
|-------|---------------|-----------|--------|
| `master-key.txt` | Manual copy | On creation/rotation | ⚠️ Manual |
| Key vault DEKs | Atlas snapshots | Daily | ✅ Automatic |
| Schema files | Git | On change | ✅ Automatic |
| Code | Git | On commit | ✅ Automatic |

---

### 9.2 Recovery Scenarios

**Database Lost/Corrupted:**
1. Restore MongoDB Atlas from snapshot
2. Verify `master-key.txt` exists
3. Run `decrypt_data.py` to confirm

**Master Key Lost:**
1. Retrieve from encrypted backup
2. Restore with `chmod 600 master-key.txt`
3. Verify decryption works

⚠️ **If no backup exists:** Data is permanently lost. MongoDB cannot recover keys.

---

## 10. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `ServerSelectionTimeoutError` | IP not in Atlas allowlist | Add IP in Atlas → Network Access |
| `ModuleNotFoundError` | Wrong directory | Run from project root |
| `FileNotFoundError: master-key.txt` | Key missing | Restore from backup |
| `Unable to decrypt field` | Wrong master key | Restore original key |
| Key vault empty | DEK deleted | Restore from Atlas snapshot |

---

## 11. Compliance

### 11.1 What This POC Provides

| Standard | Requirement | How Addressed |
|----------|-------------|---------------|
| PCI-DSS 3.5 | Encrypt cardholder data | ✅ AES-256 on credit card field |
| GDPR Art. 32 | Protect personal data | ✅ Field-level encryption = pseudonymisation |
| HIPAA | Encrypt ePHI | ✅ Encryption at rest implemented |
| SOC 2 CC6 | Encryption controls | ✅ Cryptographic controls documented |

---

### 11.2 What Is Missing

| Standard | Gap |
|----------|-----|
| PCI-DSS | Key rotation, audit logging, formal policies |
| GDPR | Data subject procedures, breach notification |
| HIPAA | BAAs, access logging, risk assessment |
| SOC 2 | Change management, incident response, audit |

⚠️ **Important:** Technical controls implemented. Operational controls and audits required for certification.

---

## 12. Performance

| Operation | Overhead | Notes |
|-----------|----------|-------|
| DEK retrieval (first) | 1 MongoDB round-trip | Cached thereafter |
| Encrypt per field | ~0.1-0.5 ms | Negligible for POC workloads |
| Decrypt per field | ~0.1-0.5 ms | Decrypt only needed fields |
| Deterministic query | Same as plaintext | With index |
| Random query | Full scan | Don't filter on random-encrypted fields |

---

## 13. Roadmap

### Phase 1 — Operational Hardening (Required)
- [ ] Migrate master key to AWS KMS or HashiCorp Vault
- [ ] Implement key rotation (`rewrapManyDataKey()`)
- [ ] Enable Atlas audit logging on key vault
- [ ] Add per-environment master keys
- [ ] Enforce `chmod 600` in setup scripts

### Phase 2 — Monitoring
- [ ] Log all decrypt operations
- [ ] Alert on >3 decryption failures in 5 minutes
- [ ] Alert on key vault reads from unexpected IPs
- [ ] Encryption/decryption metrics dashboard

### Phase 3 — Production
- [ ] Automated master key backup
- [ ] Formal key rotation schedule
- [ ] Incident response runbook
- [ ] Compliance audit preparation

---

## 14. Pre-Deployment Checklist

- [ ] Master key generated and backed up
- [x] `master-key.txt` in `.gitignore`
- [ ] Atlas IP allowlist restricted
- [ ] Schema encryption modes reviewed
- [ ] Decryption tested against live data
- [ ] MongoDB connection verified with TLS

---

## 15. Known Limitations

1. **Master key is a local file** — No hardware protection
2. **No key rotation** — Keys are static
3. **No audit logging** — Key vault access not monitored
4. **No environment separation** — Same structure for all environments
5. **No automated backup** — Manual procedure only

---

## 16. Security Contacts

| Role | Responsibility |
|------|----------------|
| Systems Engineer | Implementation, maintenance |
| Security Team | Threat assessment, compliance |
| DevOps | Backup verification, monitoring setup |

---

## 17. Glossary

| Term | Definition |
|------|------------|
| **AES-256-CBC** | Bank-grade encryption algorithm (256-bit key) |
| **Cipher text** | Scrambled, unreadable encrypted data |
| **CSFLE** | Client-Side Field Level Encryption — encryption in our app, not MongoDB |
| **DEK** | Data Encryption Key — encrypts specific fields |
| **Deterministic** | Same input = same output (searchable) |
| **KEK** | Key Encryption Key — the master key |
| **Key Vault** | MongoDB collection storing encrypted DEKs |
| **KMS** | Key Management Service (AWS KMS, HashiCorp Vault) |
| **Plain text** | Original readable data before encryption |
| **Random** | Same input = different output (max security) |
| **Schema file** | JSON config defining which fields to encrypt |
| **TLS** | Secure connection between app and MongoDB |

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | March 13, 2026 | Aryan Karki | Initial POC documentation |

---

**Built by Aryan Karki @ Xuno**  
*Internal use only. Do not distribute externally.*
