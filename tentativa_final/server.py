# server.py
from flask import Flask, request, send_from_directory, jsonify
import os
import requests
import threading

app = Flask(__name__)

# === CONFIGURAÇÕES ===
BASE_DIR = "/home/vagrant/server"
IS_SECONDARY = os.environ.get("IS_SECONDARY", "0") == "1"
SECONDARY_URL = "http://192.168.60.102:5000"  # Muda para IP real do secundário

# === LOCKS POR CAMINHO ===
locks = {}
locks_lock = threading.Lock()

def get_lock(path):
    with locks_lock:
        if path not in locks:
            locks[path] = threading.Lock()
        return locks[path]

# === REPLICAÇÃO PASSIVA ===
def replicate_to_secondary(endpoint, path, method="POST", data=None):
    if IS_SECONDARY:
        return  # não replicar em cadeia

    url = f"{SECONDARY_URL}/{endpoint}/{path}"
    try:
        if method == "POST":
            requests.post(url, data=data, timeout=0.5)
        elif method == "DELETE":
            requests.delete(url, timeout=0.5)
    except Exception as e:
        print(f"[REPLICATION ERROR] {e}")

# === ENDPOINTS ===

@app.route("/create/<path:path>", methods=["POST"])
def create_file(path):
    full_path = os.path.join(BASE_DIR, path)
    lock = get_lock(full_path)
    with lock:
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "wb"):
            pass
    replicate_to_secondary("create", path)
    return "OK", 200

@app.route("/list/<path:path>", methods=["GET"])
def list_dir(path):
    full_path = os.path.join(BASE_DIR, path)
    if os.path.isdir(full_path):
        return jsonify(os.listdir(full_path))
    return "Not a directory", 400

@app.route("/read/<path:path>", methods=["GET"])
def read_file(path):
    full_path = os.path.join(BASE_DIR, path)
    if not os.path.isfile(full_path):
        return "Not a file", 400

    range_header = request.headers.get("Range")
    try:
        with open(full_path, "rb") as f:
            if range_header:
                _, range_spec = range_header.split("=")
                start_str, end_str = range_spec.split("-")
                start = int(start_str)
                end = int(end_str)
                f.seek(start)
                data = f.read(end - start + 1)
                return data, 206  # Partial Content
            else:
                return f.read(), 200
    except Exception as e:
        return str(e), 500

@app.route("/write/<path:path>", methods=["POST"])
def write_file(path):
    full_path = os.path.join(BASE_DIR, path)
    lock = get_lock(full_path)
    offset = int(request.headers.get("X-Offset", "0"))
    data = request.data

    with lock:
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        mode = "r+b" if os.path.exists(full_path) else "wb"
        with open(full_path, mode) as f:
            f.seek(offset)
            f.write(data)

    replicate_to_secondary("write", path, method="POST", data=data)
    return "OK", 200

@app.route("/truncate/<path:path>", methods=["POST"])
def truncate_file(path):
    full_path = os.path.join(BASE_DIR, path)
    length = int(request.headers.get("X-Length", "0"))
    try:
        with open(full_path, "r+b") as f:
            f.truncate(length)
        return "OK", 200
    except Exception as e:
        return str(e), 500

@app.route("/mkdir/<path:path>", methods=["POST"])
def mkdir(path):
    full_path = os.path.join(BASE_DIR, path)
    lock = get_lock(full_path)
    with lock:
        os.makedirs(full_path, exist_ok=True)
    replicate_to_secondary("mkdir", path)
    return "OK", 200

@app.route("/delete/<path:path>", methods=["DELETE"])
def delete_file(path):
    full_path = os.path.join(BASE_DIR, path)
    lock = get_lock(full_path)
    with lock:
        if os.path.isfile(full_path):
            os.remove(full_path)
            replicate_to_secondary("delete", path, method="DELETE")
            return "OK", 200
    return "Not a file", 400

@app.route("/rmdir/<path:path>", methods=["DELETE"])
def remove_dir(path):
    full_path = os.path.join(BASE_DIR, path)
    lock = get_lock(full_path)
    with lock:
        if os.path.isdir(full_path) and not os.listdir(full_path):
            os.rmdir(full_path)
            replicate_to_secondary("rmdir", path, method="DELETE")
            return "OK", 200
    return "Not an empty directory", 400

@app.route("/stat/", defaults={"path": ""}, methods=["GET"])
@app.route("/stat/<path:path>", methods=["GET"])
def stat(path):
    full_path = os.path.join(BASE_DIR, path)
    try:
        st = os.stat(full_path)
        from stat import S_IFDIR, S_IFREG
        mode = st.st_mode
        if os.path.isdir(full_path):
            mode = S_IFDIR | 0o755
        elif os.path.isfile(full_path):
            mode = S_IFREG | 0o644
        return jsonify({
            "st_mode": mode,
            "st_size": st.st_size,
            "st_uid": st.st_uid,
            "st_gid": st.st_gid,
            "st_mtime": st.st_mtime
        })
    except FileNotFoundError:
        return "Not found", 404

# === INICIAR SERVIDOR ===
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
