from flask import Flask, request, jsonify
from common.utils import validate_file_path
from servers.replica_manager import ReplicaManager
import argparse
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
storage = {}
metadata = {}

parser = argparse.ArgumentParser(description='Servidor de Armazenamento Distribuído')
parser.add_argument('--port', type=int, default=5000, help='Porta do servidor')
args = parser.parse_args()

SERVERS = ['http://192.168.60.11:5000', 'http://192.168.60.12:5001']

@app.route('/metadata/<path:filepath>', methods=['GET'])
def handle_metadata(filepath):
    try:
        filepath = '/' + filepath.lstrip('/')  # Normalização com barra inicial
        if not validate_file_path(filepath):
            return jsonify({'error': 'Invalid path'}), 400
        return jsonify(metadata.get(filepath, {})), 200
    except Exception as e:
        logger.error(f"Erro em metadata: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/data/<path:filepath>', methods=['PUT', 'GET'])
def handle_data(filepath):
    try:
        filepath = '/' + filepath.lstrip('/')  # Garante caminho absoluto
        
        if not validate_file_path(filepath):
            return jsonify({'error': 'Invalid path'}), 400

        if request.method == 'PUT':
            data = request.data
            storage[filepath] = data
            metadata[filepath] = {
                'st_mode': 0o100644,
                'st_size': len(data),
                'st_blocks': (len(data) + 511) // 512,
            }
            current_server = f"http://{request.host}"
            ReplicaManager(servers=[s for s in SERVERS if s != current_server]).replicate(filepath, data)
            logger.info(f"Arquivo {filepath} armazenado (Tamanho: {len(data)} bytes)")
            return jsonify({'status': 'ok'}), 200
            
        elif request.method == 'GET':
            if filepath not in storage:
                return jsonify({'error': 'File not found'}), 404
            return storage[filepath], 200
            
    except Exception as e:
        logger.error(f"Erro em data: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info(f"Servidor iniciado em 0.0.0.0:{args.port}")
    app.run(host='0.0.0.0', port=args.port)
