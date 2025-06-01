import os
import requests
from common.caching import LRUCache
from common.utils import consistent_hash, get_healthy_servers

class DistributedFileOperations:
    def __init__(self, servers=['http://server1:5000', 'http://server2:5000']):
        self.servers = servers
        self.metadata_cache = LRUCache(1000)
        self.replica_manager = ReplicaManager()

    def get_metadata(self, path):
        if path in self.metadata_cache:
            return self.metadata_cache.get(path)
        
        for server in get_healthy_servers(self.servers):
            try:
                response = requests.get(f"{server}/metadata/{path}")
                if response.status_code == 200:
                    metadata = response.json()
                    self.metadata_cache.put(path, metadata)
                    return metadata
            except requests.exceptions.ConnectionError:
                continue
        return {'st_mode': 0o100644, 'st_size': 0}

    def read_data(self, path, size, offset):
        primary = self.servers[consistent_hash(path, len(self.servers))]
        replicas = self.replica_manager.select_replica_nodes(primary, self.servers)
        
        for server in replicas:
            try:
                response = requests.get(f"{server}/data/{path}", headers={'Range': f'bytes={offset}-{offset+size-1}'})
                if response.status_code == 200:
                    return response.content
            except requests.exceptions.ConnectionError:
                continue
        raise FileNotFoundError

    def write_data(self, path, data):
        primary = self.servers[consistent_hash(path, len(self.servers))]
        replicas = self.replica_manager.select_replica_nodes(primary, self.servers)
        
        for server in [primary] + replicas:
            try:
                response = requests.put(f"{server}/data/{path}", data=data)
                if response.status_code != 200:
                    raise IOError("Failed to write to server")
            except requests.exceptions.ConnectionError:
                continue
