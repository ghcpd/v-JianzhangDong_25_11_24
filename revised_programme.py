import os
import json
import sqlite3
import requests
import shutil
from urllib.parse import urlparse
from flask import Flask, request, abort

app = Flask(__name__)

# Load secrets from environment variables, provide safe defaults
THIRD_PARTY_API_KEY = os.getenv("THIRD_PARTY_API_KEY")
JWT_SECRET = os.getenv("JWT_SECRET")
DB_PATH = os.getenv("DB_PATH", "user.db")

# Simple allowlist for remote fetchers (prevent SSRF)
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "api.example.com").split(",")


def get_user_by_name(username):
    # Use parameterized SQL queries to prevent SQL injection
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        query = "SELECT id, name, email FROM users WHERE name = ?"
        cursor.execute(query, (username,))
        result = cursor.fetchall()
    finally:
        conn.close()
    return result


def is_allowed_url(url):
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = parsed.hostname
    return host in ALLOWED_HOSTS


def fetch_remote_resource(url):
    # Prevent SSRF by validating against allowlist and setting timeouts
    if not is_allowed_url(url):
        raise ValueError("URL not allowed")

    res = requests.get(url, timeout=5)
    res.raise_for_status()
    return res.text


def run_backup(filename):
    # Avoid shell commands; restrict filename and use safe archive builder
    safe_name = os.path.basename(filename)
    archive_name = shutil.make_archive("backup", "gztar", root_dir=".", base_dir=safe_name)
    # Use absolute path to avoid relative path surprises
    return archive_name


def load_config(config_str):
    # Only accept JSON format. Don't use eval or unsafe deserializers.
    return json.loads(config_str)


@app.route("/user", methods=["GET"])
def user_route():
    username = request.args.get("username", "")
    return {"data": get_user_by_name(username)}


@app.route("/fetch", methods=["POST"])
def fetch_route():
    payload = request.get_json(silent=True) or {}
    url = payload.get("url")
    if not url:
        abort(400, "Missing url")
    try:
        data = fetch_remote_resource(url)
    except Exception as e:
        abort(400, str(e))
    return {"data": data}


@app.route("/backup", methods=["POST"])
def backup_route():
    payload = request.get_json(silent=True) or {}
    filename = payload.get("filename")
    if not filename:
        abort(400, "Missing filename")
    try:
        archive = run_backup(filename)
    except Exception as e:
        abort(400, str(e))
    return {"status": "ok", "archive": archive}


@app.route("/config", methods=["POST"])
def config_route():
    data = request.data.decode()
    try:
        cfg = load_config(data)
    except json.JSONDecodeError:
        abort(400, "Invalid JSON config")
    return cfg


if __name__ == "__main__":
    # Do not enable debug mode in production
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", 5000)), debug=False)
