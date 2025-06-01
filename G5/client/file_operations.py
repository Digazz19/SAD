# client/file_operations.py
import os
import requests
import logging
from common.caching import LRUCache
from common.utils import consistent_hash, get_healthy_servers
from servers.replica_manager import ReplicaManager

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DistributedFileOperations:
    def __init__(self, servers=['http://192.168.60.11:5000', 'http://192.168.60.12:5001']):
        self.servers = servers
        self.metadata_cache = LRUCache(1000)
        self.replica_manager = ReplicaManager(servers=self.servers)  # Passar lista de servidores
        
    def get_metadata(self, path):
        if path in self.metadata_cache:
            return self.metadata_cache.get(path)
        
        for server in get_healthy_servers(self.servers):
            try:
                response = requests.get(f"{server}/metadata/{path}", timeout=2)
                if response.status_code == 200:
                    metadata = response.json()
                    self.metadata_cache.put(path, metadata)
                    return metadata
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
                logger.warning(f"Falha ao conectar em {server}: {str(e)}")
                continue
        return {'st_mode': 0o100644, 'st_size': 0}

    def read_data(self, path, size, offset):
        try:
            primary_index = consistent_hash(path, len(self.servers))
            primary = self.servers[primary_index]
            
            replicas = self.replica_manager.select_replica_nodes(primary, self.servers)
            
            for server in [primary] + replicas:
                try:
                    response = requests.get(
                        f"{server}/data/{path}",
                        headers={'Range': f'bytes={offset}-{offset+size-1}'},
                        timeout=5
                    )
                    if response.status_code == 200:
                        return response.content
                except requests.exceptions.RequestException:
                    continue
            raise FileNotFoundError(f"Arquivo {path} não encontrado em nenhum servidor")
            
        except Exception as e:
            logger.error(f"Erro na leitura: {str(e)}")
            raise

    def write_data(self, path, data):
        try:
            primary_index = consistent_hash(path, len(self.servers))
            primary = self.servers[primary_index]
            
            replicas = self.replica_manager.select_replica_nodes(primary, self.servers)
            
            # Escrever no primário primeiro
            response = requests.put(f"{primary}/data/{path}", data=data, timeout=5)
            if response.status_code != 200:
                raise IOError("Falha ao escrever no servidor primário")
            
            # Replicação paralela
            self.replica_manager.replicate(path, data)
            
        except Exception as e:
            logger.error(f"Erro na escrita: {str(e)}")
            raise

    def check_server_health(self, server):
        try:
            response = requests.get(f"{server}/health", timeout=2)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False
