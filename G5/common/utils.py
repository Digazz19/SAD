import hashlib
import json
from functools import lru_cache
from typing import Dict, List

def consistent_hash(key: str, nodes: int = 3) -> int:
    """Distribuição consistente de dados usando SHA-256."""
    digest = hashlib.sha256(key.encode()).hexdigest()
    return int(digest, 16) % nodes

def serialize_metadata(metadata: Dict) -> bytes:
    """Serializa metadados para armazenamento/transmissão."""
    return json.dumps(metadata).encode('utf-8')

def deserialize_metadata(data: bytes) -> Dict:
    """Desserializa metadados recebidos."""
    return json.loads(data.decode('utf-8'))

@lru_cache(maxsize=128)
def get_healthy_servers(known_servers: List[str]) -> List[str]:
    """Retorna servidores ativos (implementação básica)."""
    # Implementar lógica de health check real em produção
    return known_servers

def validate_file_path(path: str) -> bool:
    """Valida caminhos de ficheiro para prevenir path traversal."""
    return not ('../' in path or '//' in path)

# Exemplo de uso:
if __name__ == "__main__":
    print("Hash para 'model_weights.pt':", consistent_hash("model_weights.pt"))
