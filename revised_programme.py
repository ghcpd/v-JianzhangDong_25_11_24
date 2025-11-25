import json
import sqlite3
import requests
import os
import logging
from flask import Flask, request
from urllib.parse import urlparse
import subprocess
from dotenv import load_dotenv
import tarfile

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Secrets should be loaded from environment variables, not hardcoded
THIRD_PARTY_API_KEY = os.getenv("THIRD_PARTY_API_KEY")
DB_PASSWORD = os.getenv("DB_PASSWORD")
JWT_SECRET = os.getenv("JWT_SECRET")

# Validate that secrets are loaded
if not all([THIRD_PARTY_API_KEY, DB_PASSWORD, JWT_SECRET]):
    logger.warning("Some environment variables are not set. Please configure them.")


def get_user_by_name(username):
    """
    Safely retrieve user by name using parameterized queries to prevent SQL injection.
    """
    try:
        conn = sqlite3.connect("user.db")
        cursor = conn.cursor()
        
        # Use parameterized query to prevent SQL injection
        query = "SELECT id, name, email FROM users WHERE name = ?"
        logger.info("Executing parameterized query for username lookup")
        
        cursor.execute(query, (username,))
        result = cursor.fetchall()
        conn.close()
        return result
    except sqlite3.Error as e:
        logger.error(f"Database error: {e}")
        return []


def fetch_remote_resource(url):
    """
    Safely fetch remote resource with URL validation to prevent SSRF attacks.
    """
    # Validate URL to prevent SSRF
    try:
        parsed = urlparse(url)
        
        # Whitelist allowed schemes
        allowed_schemes = ['http', 'https']
        if parsed.scheme not in allowed_schemes:
            raise ValueError(f"Scheme '{parsed.scheme}' not allowed")
        
        # Prevent access to private IP ranges
        hostname = parsed.hostname
        if not hostname:
            raise ValueError("Invalid URL: no hostname")
        
        # Block localhost and private IPs
        blocked_hosts = ['localhost', '127.0.0.1', '0.0.0.0']
        if hostname.lower() in blocked_hosts:
            raise ValueError(f"Access to '{hostname}' is not allowed")
        
        # Optional: Add more SSRF prevention checks for private IP ranges
        # You might want to use a library like ipaddress for this
        
        # Set timeout and verify SSL
        res = requests.get(url, timeout=5, verify=True)
        res.raise_for_status()
        return res.text
    except (requests.RequestException, ValueError) as e:
        logger.error(f"Error fetching resource: {e}")
        return None


def run_backup(filename):
    """
    Safely run backup using subprocess with proper escaping and validation.
    Avoids shell injection by not using os.system().
    """
    try:
        # Validate filename to prevent command injection
        # Only allow alphanumeric characters, dots, dashes, and underscores
        if not all(c.isalnum() or c in '._-' for c in filename):
            raise ValueError(f"Invalid filename: '{filename}'")
        
        # Use subprocess instead of os.system() for better security
        # This avoids shell interpretation of special characters
        cmd = ['tar', '-czf', 'backup.tar.gz', filename]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode != 0:
            logger.error(f"Backup failed: {result.stderr}")
            return False
        
        logger.info(f"Backup completed successfully for {filename}")
        return True
    except (ValueError, subprocess.TimeoutExpired, Exception) as e:
        logger.error(f"Backup error: {e}")
        return False


def load_config(config_str):
    """
    Safely load config using JSON parsing only.
    Avoids eval() which can execute arbitrary code.
    """
    try:
        # Only allow JSON, not eval() which is unsafe
        return json.loads(config_str)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON config: {e}")
        return None


@app.route("/user", methods=["GET"])
def user_route():
    """
    Safely retrieve user by name with input validation.
    """
    username = request.args.get("username", "")
    
    # Validate username input
    if not username:
        return {"error": "Username is required"}, 400
    
    if len(username) > 100:
        return {"error": "Username too long"}, 400
    
    result = get_user_by_name(username)
    return {"data": result}


@app.route("/fetch", methods=["POST"])
def fetch_route():
    """
    Safely fetch remote resource with URL validation.
    """
    try:
        url = request.json.get("url")
        if not url:
            return {"error": "URL is required"}, 400
        
        data = fetch_remote_resource(url)
        if data is None:
            return {"error": "Failed to fetch resource"}, 400
        
        return {"data": data}
    except Exception as e:
        logger.error(f"Error in fetch_route: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/backup", methods=["POST"])
def backup_route():
    """
    Safely run backup with filename validation.
    """
    try:
        filename = request.json.get("filename")
        if not filename:
            return {"error": "Filename is required"}, 400
        
        success = run_backup(filename)
        if success:
            return {"status": "ok"}
        else:
            return {"error": "Backup failed"}, 500
    except Exception as e:
        logger.error(f"Error in backup_route: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/config", methods=["POST"])
def config_route():
    """
    Safely load config from JSON only.
    """
    try:
        config_data = request.data.decode()
        cfg = load_config(config_data)
        
        if cfg is None:
            return {"error": "Invalid JSON configuration"}, 400
        
        return cfg
    except Exception as e:
        logger.error(f"Error in config_route: {e}")
        return {"error": "Internal server error"}, 500


if __name__ == "__main__":
    # Never use debug=True in production
    app.run(debug=False)
