# servers/replica_manager.py
import requests

class ReplicaManager:
    def __init__(self, replication_factor=2):
        self.replication_factor = replication_factor
        self.servers = ['http://192.168.60.11:5000', 'http://192.168.60.12:5001']  # Lista explícita

    def replicate(self, path, data):
        for server in self.servers:
            try:
                requests.put(f"{server}/data/{path}", data=data, timeout=1)
            except requests.exceptions.RequestException:
                continue
