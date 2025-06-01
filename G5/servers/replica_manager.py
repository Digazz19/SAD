import requests
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ReplicaManager:
    def __init__(self, replication_factor=2, servers=None):
        self.servers = servers or [
            'http://192.168.60.11:5000',
            'http://192.168.60.12:5001'
        ]  # Fechar a lista
        self.replication_factor = replication_factor

    def replicate(self, path, data):
        replicated = 0
        for server in self.servers:
            try:
                response = requests.put(
                    f"{server}/data/{path.lstrip('/')}",
                    data=data,
                    timeout=1
                )  # Fechar parêntese
                if response.status_code == 200:
                    replicated += 1
                    logger.info(f"Replicação bem-sucedida para {server}")
            except requests.exceptions.RequestException as e:
                logger.warning(f"Falha na replicação para {server}: {str(e)}")
        
        logger.info(f"Replicação concluída: {replicated}/{len(self.servers)} servidores")
