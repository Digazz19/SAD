# servers/storage_server.py
from flask import Flask, request, jsonify
from common.utils import validate_file_path
from servers.replica_manager import ReplicaManager
import argparse
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
storage = {}
metadata = {}

# Configurar porta via argumento de linha de comando
parser = argparse.ArgumentParser(description='Servidor de Armazenamento Distribuído')
parser.add_argument('--port', type=int, default=5000, help='Porta do servidor')
args = parser.parse_args()

# Lista de servidores (ajuste conforme seu ambiente)
SERVERS = [
    f'http://192.168.60.11:5000',
    f'http://192.168.60.12:5001'
]

@app.route('/metadata/<path:filepath>', methods=['GET'])
def handle_metadata(filepath):
    """Endpoint para recuperação de metadados"""
    try:
        filepath = filepath.lstrip('/')  # Normalizar caminho
        if not validate_file_path(filepath):
            return jsonify({'error': 'Invalid path'}), 400
            
        return jsonify(metadata.get(filepath, {})), 200
        
    except Exception as e:
        logger.error(f"Erro em metadata: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/data/<path:filepath>', methods=['PUT', 'GET'])
def handle_data(filepath):
    """Endpoint principal para operações de dados"""
    try:
        filepath = filepath.lstrip('/')  # Normalizar caminho
        
        if not validate_file_path(filepath):
            return jsonify({'error': 'Invalid path'}), 400

        if request.method == 'PUT':
            # Operação de escrita
            data = request.data
            storage[filepath] = data
            metadata[filepath] = {
                'st_mode': 0o100644,
                'st_size': len(data),
                'st_blocks': (len(data) + 511) // 512
            }
            
            # Replicação para outros nós
            ReplicaManager(servers=SERVERS).replicate(filepath, data)
            
            return jsonify({'status': 'ok', 'bytes_received': len(data)}), 200

        elif request.method == 'GET':
            # Operação de leitura
            if filepath not in storage:
                return jsonify({'error': 'File not found'}), 404
                
            return storage[filepath], 200

    except Exception as e:
        logger.error(f"Erro em data: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info(f"Iniciando servidor de armazenamento na porta {args.port}")
    app.run(host='0.0.0.0', port=args.port)
