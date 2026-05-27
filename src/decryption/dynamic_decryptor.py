"""
MongoDB CSFLE - Dynamic Decryption Engine

Decrypts any JSON data based on schema configuration.
"""

from pymongo.encryption import ClientEncryption
from bson.codec_options import CodecOptions
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.config import Config


class DynamicDecryptor:
    """Schema-driven decryption for any data structure"""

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

        self.data_keys = {}

    def _get_dek(self, key_alt_name):
        """Get an existing data encryption key by alt name."""
        if key_alt_name in self.data_keys:
            return self.data_keys[key_alt_name]

        key_vault = self.client['encryption']['__keyVault']
        key_doc = key_vault.find_one({'keyAltNames': key_alt_name})

        if not key_doc:
            raise ValueError(f'Data encryption key not found: {key_alt_name}')

        self.data_keys[key_alt_name] = key_doc['_id']
        return self.data_keys[key_alt_name]

    def load_schema(self, schema_path):
        """Load schema configuration from JSON file"""
        with open(schema_path, 'r') as f:
            return json.load(f)

    def _encrypted_field_config(self, schema, field):
        """Return encryption config for a field, if the schema marks it encrypted."""
        return next(
            (
                enc_field for enc_field in schema.get('encrypted_fields', [])
                if enc_field.get('field') == field
            ),
            None
        )

    def _encrypt_query_value(self, value, enc_field):
        """Encrypt a query value for deterministic encrypted field lookup."""
        encryption_type = enc_field.get('encryption_type', 'deterministic')

        if encryption_type != 'deterministic':
            raise ValueError(
                f"Cannot query encrypted field with {encryption_type} encryption"
            )

        dek = self._get_dek(enc_field.get('key_alt_name', 'default_dek'))
        return self.client_encryption.encrypt(
            str(value),
            'AEAD_AES_256_CBC_HMAC_SHA_512-Deterministic',
            dek
        )

    def decrypt_document(self, document, schema):
        """Decrypt fields in a document based on schema"""
        decrypted_doc = {}

        for key, value in document.items():
            if key == '_id':
                decrypted_doc[key] = value
                continue

            # Check if this field should be decrypted
            is_encrypted_field = any(
                ef['field'] == key 
                for ef in schema.get('encrypted_fields', [])
            )

            if is_encrypted_field and isinstance(value, bytes):
                try:
                    decrypted_doc[key] = self.client_encryption.decrypt(value)
                except Exception:
                    decrypted_doc[key] = value
            else:
                decrypted_doc[key] = value

        return decrypted_doc

    def find_and_decrypt_all(self, collection_name, schema):
        """Fetch all documents and decrypt them"""
        collection = self.client[Config.MONGODB_DATABASE()][collection_name]
        
        decrypted_documents = []
        for doc in collection.find():
            decrypted_doc = self.decrypt_document(doc, schema)
            decrypted_documents.append(decrypted_doc)

        return decrypted_documents

    def find_and_decrypt_by_id(self, collection_name, doc_id, schema):
        """Fetch a document by ID and decrypt it"""
        collection = self.client[Config.MONGODB_DATABASE()][collection_name]
        
        doc = collection.find_one({'_id': doc_id})
        if doc:
            return self.decrypt_document(doc, schema)
        return None

    def find_and_decrypt_by_field(self, collection_name, field, value, schema):
        """Fetch documents by field and decrypt them"""
        collection = self.client[Config.MONGODB_DATABASE()][collection_name]
        enc_field = self._encrypted_field_config(schema, field)
        query_value = (
            self._encrypt_query_value(value, enc_field)
            if enc_field else value
        )
        
        decrypted_documents = []
        for doc in collection.find({field: query_value}):
            decrypted_doc = self.decrypt_document(doc, schema)
            decrypted_documents.append(decrypted_doc)

        return decrypted_documents

    def close(self):
        self.client_encryption.close()
        self.client.close()
