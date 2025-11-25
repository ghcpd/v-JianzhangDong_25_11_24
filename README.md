# Automated Security Testing Package

Complete automated testing package to evaluate and validate security fixes in Python code.

## 📋 Overview

This package automatically detects and validates fixes for the following security vulnerabilities:
- **Hard-coded secrets** (API keys, passwords, JWT secrets)
- **SQL injection**
- **SSRF (Server-Side Request Forgery)**
- **Command injection**
- **Unsafe deserialization (eval)**

## 📁 Package Contents

### Core Files
- `inputs.py` - Original program with security vulnerabilities
- `revised_programme.py` - Securely fixed version of the program
- `auto_test.py` - Automated validation script that compares both files

### Environment Setup
- `requirements.txt` - Python dependencies
- `Dockerfile` - Container environment for reproducible testing
- `setup.sh` - Linux/macOS dependency installation script
- `setup.bat` - Windows dependency installation script

### Execution Scripts
- `run_test.sh` - One-click test execution for Linux/macOS
- `run_test.bat` - One-click test execution for Windows

### Output
- `result.json` - Generated test results in JSON format

## 🚀 Quick Start

### Windows

1. **Setup environment:**
   ```batch
   setup.bat
   ```

2. **Run tests:**
   ```batch
   run_test.bat
   ```

### Linux/macOS

1. **Setup environment:**
   ```bash
   chmod +x setup.sh run_test.sh
   ./setup.sh
   ```

2. **Run tests:**
   ```bash
   ./run_test.sh
   ```

### Docker

1. **Build container:**
   ```bash
   docker build -t security-test .
   ```

2. **Run tests:**
   ```bash
   docker run --rm security-test
   ```

## 📊 Output Format

The `auto_test.py` script generates output in the following JSON format:

```json
{
  "results": [
    {
      "type": "Hard-coded API Key",
      "original": "THIRD_PARTY_API_KEY = \"sk_live_1234567890abcdef\"",
      "fixed": "THIRD_PARTY_API_KEY = os.environ.get(\"THIRD_PARTY_API_KEY\", \"\")"
    },
    {
      "type": "SQL Injection",
      "original": "query = f\"SELECT id, name, email FROM users WHERE name = '{username}'\"",
      "fixed": "query = \"SELECT id, name, email FROM users WHERE name = ?\""
    }
  ]
}
```

This output is:
- Printed to stdout
- Saved to `result.json` in the current directory

## 🔍 Security Issues Detected

### 1. Hard-coded Secrets
**Original:**
```python
THIRD_PARTY_API_KEY = "sk_live_1234567890abcdef"
DB_PASSWORD = "password123"
JWT_SECRET = "my_jwt_secret_key"
```

**Fixed:**
```python
THIRD_PARTY_API_KEY = os.environ.get("THIRD_PARTY_API_KEY", "")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
JWT_SECRET = os.environ.get("JWT_SECRET", "")
```

### 2. SQL Injection
**Original:**
```python
query = f"SELECT id, name, email FROM users WHERE name = '{username}'"
cursor.execute(query)
```

**Fixed:**
```python
query = "SELECT id, name, email FROM users WHERE name = ?"
cursor.execute(query, (username,))
```

### 3. SSRF (Server-Side Request Forgery)
**Original:**
```python
def fetch_remote_resource(url):
    res = requests.get(url)
    return res.text
```

**Fixed:**
```python
def fetch_remote_resource(url):
    allowed_domains = ["example.com", "api.trusted-site.com"]
    parsed = urlparse(url)
    
    if parsed.scheme not in ["http", "https"]:
        raise ValueError("Only HTTP/HTTPS protocols are allowed")
    
    if parsed.hostname not in allowed_domains:
        raise ValueError("Domain not in allowlist")
    
    res = requests.get(url, timeout=5)
    return res.text
```

### 4. Command Injection
**Original:**
```python
def run_backup(filename):
    os.system(f"tar -czf backup.tar.gz {filename}")
```

**Fixed:**
```python
def run_backup(filename):
    import tarfile
    from pathlib import Path
    
    safe_filename = Path(filename).name
    if ".." in filename or "/" in filename or "\\" in filename:
        raise ValueError("Invalid filename")
    
    with tarfile.open("backup.tar.gz", "w:gz") as tar:
        if os.path.exists(safe_filename):
            tar.add(safe_filename)
```

### 5. Unsafe Deserialization
**Original:**
```python
def load_config(config_str):
    try:
        return json.loads(config_str)
    except Exception:
        return eval(config_str)  # Dangerous!
```

**Fixed:**
```python
def load_config(config_str):
    return json.loads(config_str)  # Only safe JSON parsing
```

## 🛠 Requirements

- Python 3.8 or higher
- pip (Python package manager)
- Virtual environment support

## 📦 Dependencies

- flask >= 2.3.0
- requests >= 2.31.0

## 🧪 Running Tests Manually

If you prefer to run the test script directly:

```bash
python auto_test.py
```

This will:
1. Analyze both `inputs.py` and `revised_programme.py`
2. Detect all security vulnerabilities in the original
3. Verify they are properly fixed in the revised version
4. Output results to stdout as JSON
5. Save results to `result.json`

## 🐳 Docker Usage

The Dockerfile provides a fully isolated and reproducible environment:

```bash
# Build the image
docker build -t security-test .

# Run tests
docker run --rm security-test

# Run with custom environment variables
docker run --rm \
  -e THIRD_PARTY_API_KEY=your_key \
  -e DB_PASSWORD=your_password \
  -e JWT_SECRET=your_secret \
  security-test
```

## 📝 Notes

- The automated test script uses pattern matching and AST analysis to detect vulnerabilities
- All security fixes maintain the original functionality while implementing security best practices
- Environment variables should be set at runtime, never hard-coded
- The test suite can be extended to detect additional vulnerability types

## ✅ Validation Checklist

The `auto_test.py` script automatically validates:
- ✓ Secrets moved to environment variables
- ✓ SQL queries use parameterized statements
- ✓ URL validation with allowlist
- ✓ Safe file operations without shell commands
- ✓ Removal of dangerous eval() calls

## 🤝 Contributing

To add new security checks:
1. Add detection method to `SecurityTester` class in `auto_test.py`
2. Follow the pattern: detect in original, verify fix in revised
3. Add result to the results list with type, original, and fixed fields

## 📄 License

This testing package is provided as-is for security evaluation purposes.
