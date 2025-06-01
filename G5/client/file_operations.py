import os
import requests
import logging
from common.caching import LRUCache
from common.utils import consistent_hash

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DistributedFileOperations:
    def __init__(self, servers=['http://192.168.60.11:5000', 'http://192.168.60.12:5001']):
        self.servers = servers
        self.metadata_cache = LRUCache(1000)
        self.session = requests.Session()  # Conexões persistentes

    def get_metadata(self, path):
        path = path.lstrip('/')
        cached = self.metadata_cache.get(path)
        if cached:
            return cached
        
        for server in self.servers:
            try:
                response = self.session.get(f"{server}/metadata/{path}", timeout=2)
                if response.status_code == 200:
                    metadata = response.json()
                    self.metadata_cache.put(path, metadata)
                    return metadata
            except Exception as e:
                logger.warning(f"Falha em {server}: {str(e)}")
        return {'st_mode': 0o100644, 'st_size': 0}

    def write_data(self, path, data):
        path = path.lstrip('/')
        primary_index = consistent_hash(path, len(self.servers))
        primary = self.servers[primary_index]
        
        try:
            response = self.session.put(
                f"{primary}/data/{path}",
                data=data,
                timeout=5
            )
            if response.status_code != 200:
                raise IOError("Falha na escrita primária")
        except Exception as e:
            logger.error(f"Erro crítico na escrita: {str(e)}")
            raise
