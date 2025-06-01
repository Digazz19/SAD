import requests

class ReplicaManager:
    def __init__(self):
        self.replication_factor = 2
    
    def replicate(self, path, data):
        primary_server = consistent_hash(path)
        replicas = self.select_replica_nodes(primary_server)
        
        for server in replicas:
            requests.put(
                f"http://{server}/replica/{path}",
                data=data,
                headers={'X-Replica': 'true'}
            )
    
    def check_replica_consistency(self):
        # Implementar verificação periódica de consistência
        pass
