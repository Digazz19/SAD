import requests
from common.utils import consistent_hash

class ReplicaManager:
    def __init__(self, replication_factor=2):
        self.replication_factor = replication_factor

    def replicate(self, path, data):
        primary_index = consistent_hash(path, len(self.servers))
        replicas = []
        
        for i in range(self.replication_factor):
            replica_index = (primary_index + i) % len(self.servers)
            replicas.append(self.servers[replica_index])
        
        for server in replicas:
            try:
                requests.put(f"{server}/data/{path}", data=data)
            except requests.exceptions.ConnectionError:
                continue
