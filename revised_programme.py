import os
import json
import sqlite3
import requests
import logging
import tarfile
from urllib.parse import urlparse
import socket
import ipaddress
from flask import Flask, request, jsonify

app = Flask(__name__)

# Load secrets from environment variables — do NOT hard-code secrets in source code.
THIRD_PARTY_API_KEY = os.environ.get("THIRD_PARTY_API_KEY")
DB_PATH = os.environ.get("DB_PATH", "user.db")
JWT_SECRET = os.environ.get("JWT_SECRET")

logging.basicConfig(level=logging.INFO)


def is_public_network_location(hostname: str) -> bool:
    """Return True if hostname resolves to a public routable address (not loopback or private)."""
    try:
        # If hostname is an IP literal, parse it.
        try:
            ip = ipaddress.ip_address(hostname)
            return ip.is_global
        except ValueError:
            # Not an IP literal — resolve the hostname
            infos = socket.getaddrinfo(hostname, None)
            for info in infos:
                addr = info[4][0]
                ip = ipaddress.ip_address(addr)
                if not ip.is_global:
                    return False
            return True
    except Exception:
        # On any error being conservative and disallowing external fetch
        return False


def get_user_by_name(username: str):
    """Safely query SQLite using parameterized queries to prevent SQL injection.

    Returns a list of user tuples (id, name, email).
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    query = "SELECT id, name, email FROM users WHERE name = ?"
    logging.info('Executing parameterized query')
    cursor.execute(query, (username,))
    result = cursor.fetchall()
    conn.close()
    return result


def fetch_remote_resource(url: str) -> str:
    """Fetch a remote resource with validation to prevent SSRF.

    Only allow http(s) schemes and public routable hostnames.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("unsupported URL scheme")

    # Reject hostnames that map to private or loopback addresses.
    host = parsed.hostname
    if not host or not is_public_network_location(host):
        raise ValueError("disallowed hostname or private address")

    resp = requests.get(url, timeout=5)
    resp.raise_for_status()
    return resp.text


def run_backup(filename: str, archive_name: str = "backup.tar.gz") -> str:
    """Safely create a tar.gz archive of a single file using the tarfile module.

    The filename is treated as a filename (basename only) to avoid directory traversal.
    Returns the path of the created archive.
    """
    safe_name = os.path.basename(filename)
    if os.path.isabs(safe_name) or safe_name != filename:
        # disallow absolute or relative directory components
        raise ValueError("invalid filename")

    if not os.path.exists(safe_name):
        # Try to find file in current directory
        raise FileNotFoundError("source file not found")

    with tarfile.open(archive_name, "w:gz") as tar:
        tar.add(safe_name, arcname=safe_name)
    return archive_name


def load_config(config_str: str):
    """Only parse JSON configuration; no eval/exec allowed."""
    try:
        return json.loads(config_str)
    except json.JSONDecodeError as exc:
        raise ValueError("invalid JSON config") from exc


@app.route("/user", methods=["GET"])
def user_route():
    username = request.args.get("username", "")
    # basic length check — limit to reasonable length
    if len(username) > 200:
        return jsonify({"error": "username too long"}), 400
    return jsonify({"data": get_user_by_name(username)})


@app.route("/fetch", methods=["POST"])
def fetch_route():
    url = (request.json or {}).get("url")
    if not url:
        return jsonify({"error": "missing url"}), 400
    try:
        return jsonify({"data": fetch_remote_resource(url)})
    except Exception as exc:
        logging.exception("failed to fetch url")
        return jsonify({"error": str(exc)}), 400


@app.route("/backup", methods=["POST"])
def backup_route():
    filename = (request.json or {}).get("filename")
    if not filename:
        return jsonify({"error": "missing filename"}), 400
    try:
        archive = run_backup(filename)
        return jsonify({"status": "ok", "archive": archive})
    except Exception as exc:
        logging.exception("backup failed")
        return jsonify({"error": str(exc)}), 400


@app.route("/config", methods=["POST"])
def config_route():
    try:
        cfg = load_config(request.data.decode())
        return jsonify(cfg)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


if __name__ == "__main__":
    # always run production-style (no debug) in the shipped program
    app.run(host="0.0.0.0", port=5000, debug=False)
