import json
import os
import certifi
from pymongo import MongoClient

class Config:
    _config = None

    @classmethod
    def _load(cls):
        if cls._config is None:
            config_path = os.environ.get('CSFLE_CONFIG_PATH')
            if not config_path:
                config_path = os.path.join(
                    os.path.dirname(__file__),
                    '..',
                    '..',
                    'data',
                    'config.json'
                )
            with open(config_path, 'r') as f:
                cls._config = json.load(f)
        return cls._config

    @classmethod
    def MONGODB_URI(cls):
        return cls._load()['mongodb']['uri']

    @classmethod
    def MONGODB_DATABASE(cls):
        return cls._load()['mongodb']['database']

    @classmethod
    def KMS_PROVIDER(cls):
        return cls._load()['encryption']['kms_provider']

    @classmethod
    def MASTER_KEY_PATH(cls):
        # Master key is at project root
        return os.path.join(
            os.path.dirname(__file__),
            '..',
            '..',
            cls._load()['encryption']['master_key_path']
        )

    @classmethod
    def KEY_VAULT_NAMESPACE(cls):
        return cls._load()['encryption']['key_vault_namespace']

    @staticmethod
    def MONGO_CLIENT(mongodb_uri):
        options = {}
        if mongodb_uri.startswith('mongodb+srv://') or 'tls=true' in mongodb_uri:
            options['tlsCAFile'] = certifi.where()
        return MongoClient(mongodb_uri, **options)
