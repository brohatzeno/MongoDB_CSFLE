# MongoDB CSFLE - System Documentation

## Project Overview

This project implements **MongoDB Client-Side Field Level Encryption (CSFLE)** for encrypting sensitive data. The system uses a **schema-driven dynamic encryption engine** that can handle any JSON data structure with configurable encryption fields.

---

## Architecture

### Directory Structure

```
mongoDB(CSFLE POC)/
├── data/                          # Data & Configuration Files
│   ├── config.json                # MongoDB connection & encryption config
│   ├── customers.json             # Customer data
│   └── customers_schema.json      # Schema defining which fields to encrypt
├── src/                           # Source Code Modules
│   ├── __init__.py
│   ├── encryption/                # Encryption Logic
│   │   ├── __init__.py
│   │   ├── credit_card_encryptor.py  (legacy - credit card specific)
│   │   └── dynamic_encryptor.py      (new - schema-driven)
│   ├── decryption/                # Decryption Logic
│   │   ├── __init__.py
│   │   ├── credit_card_decryptor.py  (legacy - credit card specific)
│   │   └── dynamic_decryptor.py      (new - schema-driven)
│   └── shared/                    # Shared Utilities
│       ├── __init__.py
│       └── config.py
├── scripts/                       # Utility Scripts
│   ├── generate_master_key.py     # Master key generation
│   └── decrypt_data.py            # Dynamic decryption runner
├── main.py                        # Dynamic encryption workflow
├── master-key.txt                 # Local encryption master key
├── requirements.txt               # Python dependencies
├── .python-version                # Pyenv Python version
└── README.md                      # Project readme
```

### Module Responsibilities

| Module | Purpose |
|--------|---------|
| `src/encryption/dynamic_encryptor.py` | **Schema-driven encryption for any data structure** |
| `src/encryption/credit_card_encryptor.py` | Legacy credit-card specific encryption |
| `src/decryption/dynamic_decryptor.py` | **Schema-driven decryption for any data structure** |
| `src/decryption/credit_card_decryptor.py` | Legacy credit-card specific decryption |
| `src/shared/config.py` | Configuration loader for MongoDB URI and encryption settings |
| `data/config.json` | MongoDB connection string and encryption parameters |
| `data/*.json` | Data files (customers, employees, etc.) |
| `data/*_schema.json` | Schema configs defining which fields to encrypt |
| `scripts/decrypt_data.py` | CLI script to decrypt and display data |
| `main.py` | Main workflow: load schema, encrypt, insert, display |

---

## Dynamic Schema System

### Schema Configuration Format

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

### Schema Fields

| Field | Description |
|-------|-------------|
| `name` | Human-readable name for this data type |
| `data_file` | JSON file containing the actual data |
| `collection` | MongoDB collection name |
| `encrypted_fields` | Array of fields to encrypt with their settings |
| `encrypted_fields[].field` | Name of the field to encrypt |
| `encrypted_fields[].encryption_type` | `deterministic` or `random` |
| `encrypted_fields[].key_alt_name` | Name for the data encryption key |
| `plaintext_fields` | Fields that remain unencrypted |

---

## Change Log

### v2.0.0 - Dynamic Schema Engine (March 2026)

#### Changes Made

1. **Schema-Driven Encryption**
   - **Before:** Hardcoded field names in code
   - **After:** Fields defined in JSON schema files

2. **Generic Encryption Engine**
   - **Before:** `CreditCardEncryptor` - only for credit cards
   - **After:** `DynamicEncryptor` - works with any schema

3. **Generic Decryption Engine**
   - **Before:** `CreditCardDecryptor` - only for credit cards
   - **After:** `DynamicDecryptor` - works with any schema

4. **Command-Line Schema Selection**
   ```bash
   pyenv exec python main.py customers_schema.json
   pyenv exec python main.py employees_schema.json
   pyenv exec python scripts/decrypt_data.py customers_schema.json
   ```

### v1.0.0 - Initial Refactoring (March 2026)

#### Changes Made

1. **Dynamic Data Loading** - From hardcoded to JSON files
2. **Directory Restructuring** - Organized into `src/`, `data/`, `scripts/`
3. **Module Separation** - Encryption, decryption, shared logic

---

## Code Evolution

### Before: Hardcoded Encryption (v1.0)

```python
def encrypt_document(self, document):
    encrypted_doc = document.copy()
    encrypted_doc['creditCard'] = self.encrypt_credit_card(document['creditCard'])
    return encrypted_doc
```

### After: Schema-Driven Encryption (v2.0)

```python
def encrypt_document(self, document, schema):
    encrypted_doc = document.copy()
    
    for enc_field in schema.get('encrypted_fields', []):
        field_name = enc_field['field']
        key_alt_name = enc_field.get('key_alt_name', 'default_dek')
        
        if field_name in encrypted_doc:
            dek = self._get_or_create_dek(key_alt_name)
            encrypted_value = self.client_encryption.encrypt(
                str(encrypted_doc[field_name]),
                'AEAD_AES_256_CBC_HMAC_SHA_512-Deterministic',
                dek
            )
            encrypted_doc[field_name] = encrypted_value
    
    return encrypted_doc
```

---

## Usage

### Encrypt Data

```bash
# Default (customers_schema.json)
pyenv exec python main.py

# Custom schema
pyenv exec python main.py employees_schema.json
```

### Decrypt Data

```bash
# Default (customers_schema.json)
pyenv exec python scripts/decrypt_data.py

# Custom schema
pyenv exec python scripts/decrypt_data.py employees_schema.json
```

### Generate Master Key

```bash
pyenv exec python scripts/generate_master_key.py
```

---

## Adding New Data Types

### Step 1: Create Data File (`data/employees.json`)

```json
[
  {
    "employeeId": "E001",
    "name": "John Doe",
    "email": "john@example.com",
    "salary": "75000",
    "bankAccount": "9876543210"
  },
  {
    "employeeId": "E002",
    "name": "Jane Smith",
    "email": "jane@example.com",
    "salary": "82000",
    "bankAccount": "1234567890"
  }
]
```

### Step 2: Create Schema File (`data/employees_schema.json`)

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

### Step 3: Run Encryption

```bash
pyenv exec python main.py employees_schema.json
```

### Step 4: Run Decryption

```bash
pyenv exec python scripts/decrypt_data.py employees_schema.json
```

---

## Errors & Resolutions

### Error 1: MongoDB Connection Failure - SSL Handshake

**Error Message:**
```
pymongo.errors.ServerSelectionTimeoutError: SSL handshake failed: 
[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error
```

**Root Cause:** IP address not whitelisted in MongoDB Atlas Network Access.

**Resolution:**
1. MongoDB Atlas → Network Access
2. Add IP address `103.181.227.250/32`
3. Wait 1-2 minutes for propagation

---

### Error 2: Module Import Errors

**Error Message:**
```
ModuleNotFoundError: No module named 'shared'
```

**Root Cause:** After restructuring, Python couldn't find modules.

**Resolution:** Added path manipulation in all modules:
```python
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
```

---

### Error 3: Schema File Not Found

**Error Message:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'data/customers_schema.json'
```

**Root Cause:** Schema file missing or incorrect path.

**Resolution:** Ensure schema file exists in `data/` directory with correct naming convention: `{name}_schema.json`

---

## Configuration Files

### data/config.json

```json
{
  "mongodb": {
    "uri": "mongodb+srv://aryankarki_db_user:vkIGO4KZCA2TBicU@cluster0.vpfiufu.mongodb.net/?retryWrites=true&w=majority",
    "database": "secure_app"
  },
  "encryption": {
    "kms_provider": "local",
    "master_key_path": "master-key.txt",
    "key_vault_namespace": "encryption.__keyVault"
  }
}
```

### data/customers_schema.json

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

### data/customers.json

```json
[
  {
    "name": "John Doe",
    "email": "john.doe@example.com",
    "creditCard": "4111-1111-1111-1111"
  },
  {
    "name": "Jane Smith",
    "email": "jane.smith@company.com",
    "creditCard": "5500-0000-0000-0004"
  },
  {
    "name": "Bob Wilson",
    "email": "bob.wilson@tech.io",
    "creditCard": "3400-0000-0000-009"
  },
  {
    "name": "Alice Brown",
    "email": "alice.brown@secure.net",
    "creditCard": "6011-0000-0000-0004"
  }
]
```

---

## Dependencies

```
pymongo>=4.6.0
dnspython>=2.4.0
pycryptodome>=3.18.0
certifi
```

---

## Security Notes

1. **Master Key:** Store `master-key.txt` securely. Never commit to version control.
2. **Credentials:** MongoDB credentials in `data/config.json` should be environment-specific.
3. **Network Access:** Restrict MongoDB Atlas Network Access to specific IPs in production.
4. **Schema Files:** Keep schema files in version control (they don't contain sensitive data).
5. **Data Files:** Consider encrypting data files at rest if they contain sensitive information.
6. **Key Rotation:** Each unique `key_alt_name` creates a separate data encryption key.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         main.py                              │
│              (Dynamic Encryption Workflow)                   │
└─────────────────────────┬───────────────────────────────────┘
                          │
          ┌───────────────┴───────────────┐
          │                               │
          ▼                               ▼
┌─────────────────────┐         ┌─────────────────────┐
│  data/*.json        │         │  data/*_schema.json │
│  (Raw Data)         │         │  (Encryption Rules) │
└─────────────────────┘         └─────────────────────┘
          │                               │
          └───────────────┬───────────────┘
                          │
                          ▼
          ┌───────────────────────────────┐
          │  DynamicEncryptor             │
          │  - load_schema()              │
          │  - load_data()                │
          │  - encrypt_document()         │
          │  - insert_documents()         │
          └───────────────┬───────────────┘
                          │
                          ▼
          ┌───────────────────────────────┐
          │  MongoDB Atlas                │
          │  - Encrypted fields (Binary)  │
          │  - Plaintext fields           │
          └───────────────────────────────┘
                          │
                          ▼
          ┌───────────────────────────────┐
          │  DynamicDecryptor             │
          │  - find_and_decrypt_all()     │
          │  - decrypt_document()         │
          └───────────────┬───────────────┘
                          │
                          ▼
          ┌───────────────────────────────┐
          │  Terminal Output              │
          │  (Decrypted Data)             │
          └───────────────────────────────┘
```

---

## Future Enhancements

- [ ] Add environment variable support for sensitive config
- [ ] Implement key rotation mechanism
- [ ] Add audit logging for encryption/decryption operations
- [ ] Create CLI argument parser with more options
- [ ] Add unit tests for encryption/decryption modules
- [ ] Implement async MongoDB operations
- [ ] Add support for random encryption type
- [ ] Create web UI for schema management
- [ ] Add field validation (regex, length, format)
- [ ] Implement batch processing for large datasets
