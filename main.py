"""
MongoDB CSFLE - Dynamic Encryption Workflow

Usage:
    pyenv exec python main.py [schema_file]
    
Defaults to customers_schema.json if no schema specified.
"""

import json
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from encryption.dynamic_encryptor import DynamicEncryptor
from shared.config import Config


def main():
    print('='*50)
    print('MongoDB CSFLE - Dynamic Encryption')
    print('='*50)

    # Get schema file from command line or default
    schema_file = sys.argv[1] if len(sys.argv) > 1 else 'customers_schema.json'
    schema_path = os.path.join(os.path.dirname(__file__), 'data', schema_file)

    print(f'\nUsing schema: {schema_file}')

    encryptor = DynamicEncryptor(Config.MONGODB_URI())

    # Load schema and data
    schema = encryptor.load_schema(schema_path)
    data_path = os.path.join(os.path.dirname(__file__), 'data', schema['data_file'])
    documents = encryptor.load_data(data_path)

    print(f'✓ Loaded schema: {schema["name"]}')
    print(f'✓ Loaded {len(documents)} documents from {schema["data_file"]}')

    # Clear existing data
    collection_name = schema.get('collection', schema['name'])
    encryptor.client[Config.MONGODB_DATABASE()][collection_name].delete_many({})
    print(f'\n✓ Cleared existing data from {collection_name}')

    # Insert documents
    print('\n--- Inserting Documents ---')
    encryptor.insert_documents(collection_name, documents, schema)

    # Query all
    print(f'\n--- All Documents in {collection_name} ---')
    for doc in encryptor.find_all(collection_name):
        print(f"\n  ID: {doc['_id']}")
        for key, value in doc.items():
            if key == '_id':
                continue
            if isinstance(value, bytes):
                decrypted = encryptor.client_encryption.decrypt(value)
                print(f"  {key}: {decrypted} (decrypted)")
            else:
                print(f"  {key}: {value}")

    # Show raw data
    encryptor.show_raw_data(collection_name)
    encryptor.close()

    print('\n' + '='*50)
    print('Complete!')
    print('='*50)


if __name__ == '__main__':
    main()
