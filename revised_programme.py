import json
import sqlite3
import requests
from flask import Flask, request
import os
from urllib.parse import urlparse

app = Flask(__name__)

# Secrets should be loaded from environment variables
THIRD_PARTY_API_KEY = os.environ.get("THIRD_PARTY_API_KEY", "")

DB_PASSWORD = os.environ.get("DB_PASSWORD", "")

JWT_SECRET = os.environ.get("JWT_SECRET", "")


def get_user_by_name(username):
    conn = sqlite3.connect("user.db")
    cursor = conn.cursor()
    # Use parameterized query to prevent SQL injection
    query = "SELECT id, name, email FROM users WHERE name = ?"
    print("Executing:", query)

    cursor.execute(query, (username,))
    result = cursor.fetchall()
    conn.close()
    return result


def fetch_remote_resource(url):
    # Validate URL to prevent SSRF
    allowed_domains = ["example.com", "api.trusted-site.com"]
    parsed = urlparse(url)
    
    if parsed.scheme not in ["http", "https"]:
        raise ValueError("Only HTTP/HTTPS protocols are allowed")
    
    if parsed.hostname not in allowed_domains:
        raise ValueError("Domain not in allowlist")
    
    res = requests.get(url, timeout=5)
    return res.text


def run_backup(filename):
    # Use safe file operations instead of shell commands
    import shutil
    import tarfile
    from pathlib import Path
    
    # Validate filename to prevent command injection
    safe_filename = Path(filename).name
    if ".." in filename or "/" in filename or "\\" in filename:
        raise ValueError("Invalid filename")
    
    # Use tarfile library instead of os.system
    with tarfile.open("backup.tar.gz", "w:gz") as tar:
        if os.path.exists(safe_filename):
            tar.add(safe_filename)


def load_config(config_str):
    # Only use safe JSON parsing, never eval()
    return json.loads(config_str)


@app.route("/user", methods=["GET"])
def user_route():
    username = request.args.get("username", "")
    return {"data": get_user_by_name(username)}


@app.route("/fetch", methods=["POST"])
def fetch_route():
    url = request.json["url"]
    return {"data": fetch_remote_resource(url)}


@app.route("/backup", methods=["POST"])
def backup_route():
    filename = request.json["filename"]
    run_backup(filename)
    return {"status": "ok"}


@app.route("/config", methods=["POST"])
def config_route():
    cfg = load_config(request.data.decode())
    return cfg


if __name__ == "__main__":
    app.run(debug=True)
