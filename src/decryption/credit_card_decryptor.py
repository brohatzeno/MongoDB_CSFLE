"""
MongoDB CSFLE - Credit Card Decryption Logic
"""

from pymongo.encryption import ClientEncryption
from bson.codec_options import CodecOptions
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.config import Config


class CreditCardDecryptor:
    """CSFLE for credit card decryption"""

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

    def decrypt_credit_card(self, encrypted_value):
        """Decrypt a credit card number"""
        return self.client_encryption.decrypt(encrypted_value)

    def find_and_decrypt_all(self):
        """Find all customers and decrypt their credit cards"""
        decrypted_customers = []
        for doc in self.collection.find():
            decrypted = {
                '_id': doc['_id'],
                'name': doc['name'],
                'email': doc['email'],
                'creditCard': self.decrypt_credit_card(doc['creditCard'])
                    if isinstance(doc['creditCard'], bytes) else doc['creditCard']
            }
            decrypted_customers.append(decrypted)
        return decrypted_customers

    def find_and_decrypt_by_id(self, customer_id):
        """Find a customer by ID and decrypt their credit card"""
        doc = self.collection.find_one({'_id': customer_id})
        if doc:
            return {
                '_id': doc['_id'],
                'name': doc['name'],
                'email': doc['email'],
                'creditCard': self.decrypt_credit_card(doc['creditCard'])
            }
        return None

    def close(self):
        self.client_encryption.close()
        self.client.close()
