"""
MongoDB CSFLE - Dynamic Encryption Engine

Encrypts any JSON data based on schema configuration.
"""

from pymongo.encryption import ClientEncryption
from bson.codec_options import CodecOptions
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.config import Config


class DynamicEncryptor:
    """Schema-driven encryption for any data structure"""

    def __init__(self, mongodb_uri):
        self.client = Config.MONGO_CLIENT(mongodb_uri)

        with open(Config.MASTER_KEY_PATH(), 'rb') as f:
            self.master_key = f.read()

        self.client_encryption = ClientEncryption(
            kms_providers={Config.KMS_PROVIDER(): {'key': self.master_key}},
            key_vault_namespace=Config.KEY_VAULT_NAMESPACE(),
            key_vault_client=self.client,
            codec_options=CodecOptions()
        )

        self.data_keys = {}  # Cache for data encryption keys

    def _get_or_create_dek(self, key_alt_name):
        """Get or create a data encryption key by alt name"""
        if key_alt_name in self.data_keys:
            return self.data_keys[key_alt_name]

        key_vault = self.client['encryption']['__keyVault']
        key_doc = key_vault.find_one({'keyAltNames': key_alt_name})
        
        if key_doc:
            self.data_keys[key_alt_name] = key_doc['_id']
        else:
            self.data_keys[key_alt_name] = self.client_encryption.create_data_key(
                'local', key_alt_names=[key_alt_name]
            )
        
        return self.data_keys[key_alt_name]

    def load_schema(self, schema_path):
        """Load schema configuration from JSON file"""
        with open(schema_path, 'r') as f:
            return json.load(f)

    def load_data(self, data_path):
        """Load data from JSON file"""
        with open(data_path, 'r') as f:
            return json.load(f)

    def encrypt_document(self, document, schema):
        """Encrypt fields in a document based on schema"""
        encrypted_doc = document.copy()

        for enc_field in schema.get('encrypted_fields', []):
            field_name = enc_field['field']
            key_alt_name = enc_field.get('key_alt_name', 'default_dek')
            encryption_type = enc_field.get('encryption_type', 'deterministic')

            if field_name in encrypted_doc:
                dek = self._get_or_create_dek(key_alt_name)
                encrypted_value = self.client_encryption.encrypt(
                    str(encrypted_doc[field_name]),
                    'AEAD_AES_256_CBC_HMAC_SHA_512-Deterministic',
                    dek
                )
                encrypted_doc[field_name] = encrypted_value

        return encrypted_doc

    def _encrypted_field_config(self, schema, field):
        """Return encryption config for a field, if the schema marks it encrypted."""
        if not schema:
            return None
        return next(
            (
                enc_field for enc_field in schema.get('encrypted_fields', [])
                if enc_field.get('field') == field
            ),
            None
        )

    def _encrypt_field_value(self, value, enc_field):
        """Encrypt a single field value using the field's configured DEK."""
        key_alt_name = enc_field.get('key_alt_name', 'default_dek')
        encryption_type = enc_field.get('encryption_type', 'deterministic')

        if encryption_type != 'deterministic':
            raise ValueError(
                f"Cannot query encrypted field with {encryption_type} encryption"
            )

        dek = self._get_or_create_dek(key_alt_name)
        return self.client_encryption.encrypt(
            str(value),
            'AEAD_AES_256_CBC_HMAC_SHA_512-Deterministic',
            dek
        )

    def insert_documents(self, collection_name, documents, schema):
        """Encrypt and insert multiple documents"""
        collection = self.client[Config.MONGODB_DATABASE()][collection_name]
        
        encrypted_docs = []
        for doc in documents:
            encrypted_doc = self.encrypt_document(doc, schema)
            encrypted_docs.append(encrypted_doc)

        if encrypted_docs:
            result = collection.insert_many(encrypted_docs)
            print(f'✓ Inserted {len(result.inserted_ids)} documents into {collection_name}')
        
        return encrypted_docs

    def find_all(self, collection_name):
        """Fetch all documents from collection"""
        collection = self.client[Config.MONGODB_DATABASE()][collection_name]
        return list(collection.find())

    def find_by_field(self, collection_name, field, value, schema=None):
        """Query by plaintext fields, or deterministic encrypted fields with schema."""
        collection = self.client[Config.MONGODB_DATABASE()][collection_name]
        enc_field = self._encrypted_field_config(schema, field)
        query_value = (
            self._encrypt_field_value(value, enc_field)
            if enc_field else value
        )
        return list(collection.find({field: query_value}))

    def show_raw_data(self, collection_name):
        """Display raw data showing encrypted vs plaintext"""
        collection = self.client[Config.MONGODB_DATABASE()][collection_name]
        
        print(f'\n=== Raw Data in MongoDB: {collection_name} ===')
        for doc in collection.find():
            print(f"\n  Document ID: {doc.get('_id')}")
            for key, value in doc.items():
                if key == '_id':
                    continue
                if isinstance(value, bytes):
                    print(f"  {key}: {type(value).__name__} (ENCRYPTED)")
                else:
                    print(f"  {key}: {value} (plaintext)")

    def close(self):
        self.client_encryption.close()
        self.client.close()
