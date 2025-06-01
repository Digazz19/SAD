# servers/storage_server.py
from flask import Flask, request, jsonify
from common.utils import validate_file_path, serialize_metadata
from servers.replica_manager import ReplicaManager
import argparse

app = Flask(__name__)
storage = {}
metadata = {}

# Configurar porta via argumento
parser = argparse.ArgumentParser()
parser.add_argument('--port', type=int, default=5000, help='Porta do servidor')
args = parser.parse_args()

@app.route('/metadata/<path:filepath>', methods=['GET'])
def handle_metadata(filepath):
    if not validate_file_path(filepath):
        return jsonify({'error': 'Invalid path'}), 400
    return jsonify(metadata.get(filepath, {}))

@app.route('/data/<path:filepath>', methods=['PUT', 'GET'])  # Adicionar GET
def handle_data(filepath):
    if request.method == 'PUT':
        data = request.data
        storage[filepath] = data
        metadata[filepath] = {
            'st_mode': 0o100644,
            'st_size': len(data),
            'st_blocks': (len(data) + 511) // 512
        }
        ReplicaManager().replicate(filepath, data)  # Corrigir chamada
        return jsonify({'status': 'ok'})
    elif request.method == 'GET':
        return storage.get(filepath, b''), 200  # Retorna bytes

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=args.port)
