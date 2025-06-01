from flask import Flask, request, jsonify
from common.utils import consistent_hash

app = Flask(__name__)
storage = {}

@app.route('/metadata/<path:filepath>', methods=['GET'])
def get_metadata(filepath):
    return jsonify(storage.get(filepath, {}))

@app.route('/data/<path:filepath>', methods=['PUT'])
def write_data(filepath):
    storage[filepath] = request.data
    replicate_data(filepath, request.data)  # Chamar replica_manager
    return 'OK', 200
