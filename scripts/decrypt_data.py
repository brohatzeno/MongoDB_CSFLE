"""
MongoDB CSFLE - Dynamic Decryption Script

Decrypts and displays data based on schema configuration.

Usage:
    pyenv exec python scripts/decrypt_data.py [schema_file]
    
Defaults to customers_schema.json if no schema specified.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from decryption.dynamic_decryptor import DynamicDecryptor
from shared.config import Config


def main():
    print('='*50)
    print('MongoDB CSFLE - Dynamic Decryption')
    print('='*50)

    # Get schema file from command line or default
    schema_file = sys.argv[1] if len(sys.argv) > 1 else 'customers_schema.json'
    schema_path = os.path.join(os.path.dirname(__file__), '..', 'data', schema_file)

    print(f'\nUsing schema: {schema_file}')

    decryptor = DynamicDecryptor(Config.MONGODB_URI())

    # Load schema
    schema = decryptor.load_schema(schema_path)
    collection_name = schema.get('collection', schema['name'])

    print(f'✓ Loaded schema: {schema["name"]}')
    print(f'✓ Collection: {collection_name}')

    # Fetch and decrypt all documents
    print(f'\n--- Decrypted Data: {collection_name} ---\n')
    documents = decryptor.find_and_decrypt_all(collection_name, schema)

    if not documents:
        print('No documents found in collection.')
    else:
        for i, doc in enumerate(documents, 1):
            print(f"{i}. Document ID: {doc.get('_id')}")
            for key, value in doc.items():
                if key == '_id':
                    continue
                print(f"   {key}: {value}")
            print()

    decryptor.close()

    print('='*50)
    print(f'Total: {len(documents)} document(s) decrypted')
    print('='*50)


if __name__ == '__main__':
    main()
