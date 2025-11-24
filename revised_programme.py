import os
import json
import sqlite3
import requests
import ast
import ipaddress
import socket
import tarfile
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, request

app = Flask(__name__)

# Load sensitive values from environment variables; do not hard-code secrets.
THIRD_PARTY_API_KEY = os.getenv("THIRD_PARTY_API_KEY")
DB_PASSWORD = os.getenv("DB_PASSWORD")
JWT_SECRET = os.getenv("JWT_SECRET")


# --- Helper utilities ---

def is_safe_url(url: str) -> bool:
    """Basic SSRF protection: allow only http/https and block private/reserved IPs."""
    try:
        parsed = urlparse(url)
    except Exception:
        return False

    if parsed.scheme not in ("http", "https"):
        return False

    host = parsed.hostname
    if not host:
        return False

    try:
        addr = socket.gethostbyname(host)
        ip_obj = ipaddress.ip_address(addr)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved or ip_obj.is_link_local or ip_obj.is_multicast:
            return False
    except Exception:
        return False

    return True


def get_user_by_name(username: str):
    """Use parameterized queries to prevent SQL injection."""
    conn = sqlite3.connect("user.db")
    try:
        cursor = conn.cursor()
        query = "SELECT id, name, email FROM users WHERE name = ?"
        cursor.execute(query, (username,))
        result = cursor.fetchall()
    finally:
        conn.close()
    return result


def fetch_remote_resource(url: str) -> str:
    if not is_safe_url(url):
        raise ValueError("Unsafe URL provided")
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    return response.text


def is_safe_path(base_path: Path, target_path: Path) -> bool:
    try:
        target_path.resolve().relative_to(base_path.resolve())
        return True
    except Exception:
        return False


def run_backup(filename: str):
    """Use tarfile to avoid shell injection; restrict backup scope."""
    base_dir = Path(os.getenv("BACKUP_DIR", ".")).resolve()
    target = Path(filename)

    if not is_safe_path(base_dir, target):
        raise ValueError("Invalid backup path")
    if not target.exists():
        raise FileNotFoundError(f"File not found: {filename}")

    backup_path = base_dir / "backup.tar.gz"
    with tarfile.open(backup_path, "w:gz") as tar:
        tar.add(target, arcname=target.name)


def load_config(config_str: str):
    """Prefer JSON; fallback to ast.literal_eval for simple literals. Avoid eval."""
    try:
        return json.loads(config_str)
    except json.JSONDecodeError:
        try:
            return ast.literal_eval(config_str)
        except Exception as exc:
            raise ValueError("Invalid config payload") from exc


@app.route("/user", methods=["GET"])
def user_route():
    username = request.args.get("username", "")
    return {"data": get_user_by_name(username)}


@app.route("/fetch", methods=["POST"])
def fetch_route():
    payload = request.get_json(force=True, silent=False)
    url = payload.get("url", "")
    return {"data": fetch_remote_resource(url)}


@app.route("/backup", methods=["POST"])
def backup_route():
    payload = request.get_json(force=True, silent=False)
    filename = payload.get("filename", "")
    run_backup(filename)
    return {"status": "ok"}


@app.route("/config", methods=["POST"])
def config_route():
    cfg = load_config(request.data.decode())
    return cfg


if __name__ == "__main__":
    debug_flag = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_flag)
