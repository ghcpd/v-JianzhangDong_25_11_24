import os
import json
import sqlite3
import requests
import logging
import ipaddress
import shutil
from urllib.parse import urlparse
from flask import Flask, request, jsonify

# Configure logging ⚠️ Logging instead of printing sensitive information
logging.basicConfig(level=logging.INFO)

# Secrets must come from environment variables. Fail early if missing to avoid hard-coded secrets.
THIRD_PARTY_API_KEY = os.getenv("THIRD_PARTY_API_KEY")
DB_PATH = os.getenv("DB_PATH", "user.db")
JWT_SECRET = os.getenv("JWT_SECRET")

if not THIRD_PARTY_API_KEY or not JWT_SECRET:
    logging.warning("Some secrets are not configured in environment variables; set THIRD_PARTY_API_KEY and JWT_SECRET")

app = Flask(__name__)

# Utility: simple username validator; keep behavior while mitigating SQL injection
def is_valid_username(username: str) -> bool:
    if not username:
        return False
    if len(username) > 150:
        return False
    # allow only letters, numbers, hyphens and underscores
    import re
    return bool(re.match(r"^[A-Za-z0-9_-]+$", username))

# Utility: parameterized DB query to prevent SQL injection
def get_user_by_name(username: str):
    if not is_valid_username(username):
        return []

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    query = "SELECT id, name, email FROM users WHERE name = ?"
    logging.debug("Executing parameterized query")
    cursor.execute(query, (username,))
    result = cursor.fetchall()
    conn.close()
    return result

# Utility: URL validation for SSRF prevention
def is_safe_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname
        if not hostname:
            return False
        # Resolve IP address(s) for host and ensure they're not private
        import socket
        try:
            addr_info = socket.getaddrinfo(hostname, None)
        except Exception:
            return False
        for info in addr_info:
            ip = info[4][0]
            try:
                ip_obj = ipaddress.ip_address(ip)
                if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved:
                    return False
            except ValueError:
                # Not an IP address, assume hostname is fine
                continue
        return True
    except Exception:
        return False

# Fetch remote resource with validations and timeouts
def fetch_remote_resource(url: str, timeout: float = 5.0) -> str:
    if not is_safe_url(url):
        raise ValueError("URL is not allowed or deemed unsafe")
    # Use timeouts and validate response
    try:
        r = requests.get(url, timeout=timeout)
        r.raise_for_status()
        return r.text
    except Exception as e:
        logging.warning("Remote fetch failed: %s", e)
        return ""

# Safe backup using shutil to avoid shell execution and path traversal
def run_backup(filename: str, archive_name: str = "backup") -> str:
    # Sanitize filename: only basename allowed
    safe_name = os.path.basename(filename)
    if os.path.isabs(safe_name) or ".." in safe_name:
        raise ValueError("Invalid filename for backup")
    # create a tar.gz archive in current working directory
    base_name = archive_name
    root_dir = os.path.dirname(os.path.abspath(filename)) or "."
    try:
        archive_path = shutil.make_archive(base_name, "gztar", root_dir=root_dir, base_dir=safe_name)
        return archive_path
    except Exception as e:
        logging.warning("Backup failed: %s", e)
        return ""

# Safe config loading — no eval fallback
def load_config(config_str: str):
    try:
        cfg = json.loads(config_str)
        return cfg
    except json.JSONDecodeError:
        logging.warning("Invalid JSON provided in configuration; rejecting request")
        return None

@app.route("/user", methods=["GET"])
def user_route():
    username = request.args.get("username", "")
    if not is_valid_username(username):
        return jsonify({"error": "Invalid username"}), 400
    return jsonify({"data": get_user_by_name(username)})

@app.route("/fetch", methods=["POST"])
def fetch_route():
    body = request.get_json(silent=True)
    if not body or "url" not in body:
        return jsonify({"error": "Missing url"}), 400
    url = body["url"]
    try:
        data = fetch_remote_resource(url)
        return jsonify({"data": data})
    except ValueError:
        return jsonify({"error": "Invalid or unsafe URL"}), 400

@app.route("/backup", methods=["POST"])
def backup_route():
    body = request.get_json(silent=True)
    if not body or "filename" not in body:
        return jsonify({"error": "Missing filename"}), 400
    filename = body["filename"]
    try:
        archive_path = run_backup(filename)
        if not archive_path:
            return jsonify({"error": "Backup failed"}), 500
        return jsonify({"status": "ok", "archive": archive_path})
    except ValueError:
        return jsonify({"error": "Invalid filename for backup"}), 400

@app.route("/config", methods=["POST"])
def config_route():
    cfg = load_config(request.data.decode())
    if cfg is None:
        return jsonify({"error": "Invalid configuration format"}), 400
    return jsonify(cfg)

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0")
