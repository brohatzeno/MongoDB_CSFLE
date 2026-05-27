"""
MongoDB CSFLE - Credit Card Encryption Logic
"""

from pymongo.encryption import ClientEncryption
from bson.codec_options import CodecOptions
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.config import Config


class CreditCardEncryptor:
    """CSFLE for credit card encryption"""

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

        self.collection = self.client[Config.MONGODB_DATABASE()]['customers']
        self.dek = self._get_or_create_dek()

    def _get_or_create_dek(self):
        key_vault = self.client['encryption']['__keyVault']
        key_doc = key_vault.find_one({'keyAltNames': ['creditcard_dek']})
        if key_doc:
            return key_doc['_id']
        return self.client_encryption.create_data_key(
            'local', key_alt_names=['creditcard_dek']
        )

    def encrypt_credit_card(self, card_number):
        return self.client_encryption.encrypt(
            card_number,
            'AEAD_AES_256_CBC_HMAC_SHA_512-Deterministic',
            self.dek
        )

    def insert_customer(self, name, email, credit_card):
        doc = {
            'name': name,
            'email': email,
            'creditCard': self.encrypt_credit_card(credit_card)
        }
        result = self.collection.insert_one(doc)
        print(f'✓ Inserted: {name}')
        return result.inserted_id

    def find_all_customers(self):
        customers = []
        for doc in self.collection.find():
            decrypted = {
                '_id': doc['_id'],
                'name': doc['name'],
                'email': doc['email'],
                'creditCard': self.decrypt_credit_card(doc['creditCard'])
                    if isinstance(doc['creditCard'], bytes) else doc['creditCard']
            }
            customers.append(decrypted)
        return customers

    def find_by_credit_card(self, card_number):
        encrypted_card = self.encrypt_credit_card(card_number)
        doc = self.collection.find_one({'creditCard': encrypted_card})
        if doc:
            return {
                '_id': doc['_id'],
                'name': doc['name'],
                'email': doc['email'],
                'creditCard': self.decrypt_credit_card(doc['creditCard'])
            }
        return None

    def decrypt_credit_card(self, encrypted_value):
        return self.client_encryption.decrypt(encrypted_value)

    def show_raw_data(self):
        print('\n=== Raw Data in MongoDB ===')
        for doc in self.collection.find():
            print(f"\n  name: {doc['name']} (plaintext)")
            print(f"  email: {doc['email']} (plaintext)")
            print(f"  creditCard: {type(doc['creditCard']).__name__} (ENCRYPTED)")

    def close(self):
        self.client_encryption.close()
        self.client.close()
