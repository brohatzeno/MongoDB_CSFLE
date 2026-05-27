# MongoDB CSFLE - Credit Card Encryption

Client-Side Field Level Encryption for credit card data.

## Schema

| Field | Encryption |
|-------|------------|
| `name` | Plaintext |
| `email` | Plaintext |
| `creditCard` | Deterministic (queryable) |

## Quick Start

```bash
cp data/config.example.json data/config.json
pyenv exec python scripts/generate_master_key.py
pip install -r requirements.txt
pyenv exec python main.py
pyenv exec python scripts/decrypt_data.py
```

## Configuration

Edit `data/config.json`:

```json
{
  "mongodb": {
    "uri": "mongodb+srv://user:pass@cluster.mongodb.net/",
    "database": "secure_app"
  },
  "encryption": {
    "kms_provider": "local",
    "master_key_path": "master-key.txt",
    "key_vault_namespace": "encryption.__keyVault"
  }
}
```

For local testing, copy `data/config.local.example.json` to a private config
path and run commands with `CSFLE_CONFIG_PATH=/path/to/config.json`.

## Files

| File | Purpose |
|------|---------|
| `main.py` | Loads schema/data and inserts encrypted documents |
| `src/shared/config.py` | Configuration loader |
| `data/config.example.json` | Safe configuration template |
| `data/config.json` | Local configuration with credentials, ignored by Git |
| `master-key.txt` | Local master key, ignored by Git |
| `scripts/generate_master_key.py` | Generate master key |

## Usage

```python
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "src"))

from encryption.dynamic_encryptor import DynamicEncryptor
from shared.config import Config

encryptor = DynamicEncryptor(Config.MONGODB_URI())
schema = encryptor.load_schema("data/customers_schema.json")
documents = encryptor.load_data("data/customers.json")

# Insert
encryptor.insert_documents("customers", documents, schema)

# Query all
for customer in encryptor.find_all("customers"):
    print(customer["name"], customer["creditCard"])

# Query by deterministic encrypted field
results = encryptor.find_by_field(
    "customers",
    "creditCard",
    "4111-1111-1111-1111",
    schema
)
```

For script-style usage, run commands from the repository root. For interactive
Python sessions, either use the `sys.path` setup above or start Python with
`PYTHONPATH=src`.

## Commit Safety

`master-key.txt`, `data/config.json`, Python cache files, and local environment
files are ignored by Git. Do not commit real MongoDB credentials or encryption
keys.
