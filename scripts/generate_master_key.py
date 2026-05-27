"""
Step 1: Generate a Local Master Key

The master key is used to encrypt Data Encryption Keys (DEKs) stored in the key vault.
This script generates a cryptographically secure 96-byte random key and saves it to master-key.txt.

Security Notes:
- In production, store this key in a secure secrets manager (AWS KMS, Azure Key Vault, etc.)
- Never commit the master key to version control
- The master key must be backed up securely - losing it means losing access to encrypted data
"""

import os
from secrets import token_bytes

# Generate a 96-byte (768-bit) random master key
# MongoDB recommends at least 96 bytes for local KMS master keys
MASTER_KEY_SIZE = 96

def generate_master_key():
    """Generate and save a cryptographically secure master key"""
    # Generate random bytes using secrets module (cryptographically secure)
    master_key = token_bytes(MASTER_KEY_SIZE)
    
    # Save to file in binary mode
    with open("master-key.txt", "wb") as f:
        f.write(master_key)
    
    print(f"✓ Master key generated ({len(master_key)} bytes)")
    print("✓ Saved to master-key.txt")
    print("\n⚠️  IMPORTANT: Securely back up master-key.txt and add it to .gitignore")
    
    return master_key

if __name__ == "__main__":
    # Check if master key already exists
    if os.path.exists("master-key.txt"):
        print("⚠️  master-key.txt already exists!")
        response = input("Overwrite existing key? (y/N): ").strip().lower()
        if response != 'y':
            print("Aborted. Existing key preserved.")
            exit(0)
    
    generate_master_key()
