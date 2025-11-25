## 安全测试自动化包 / Automated Security Testing Package

This package provides a complete automated testing framework to evaluate security fixes in Python applications.

### 📋 Package Contents

#### 1. **revised_programme.py** - Fixed Secure Version
The corrected version of `inputs.py` with all security vulnerabilities fixed:

**Security Issues Fixed:**
- ✅ **Secret Exposure**: Hardcoded secrets moved to environment variables (`.env`)
- ✅ **SQL Injection**: Parameterized queries using cursor.execute with placeholders
- ✅ **Command Injection**: Using `subprocess.run()` instead of `os.system()`
- ✅ **Server-Side Request Forgery (SSRF)**: URL validation and hostname blocking
- ✅ **Unsafe Deserialization**: Removed `eval()`, using `json.loads()` only
- ✅ **Debug Mode**: Set `debug=False` in production
- ✅ **Input Validation**: Added length checks and character validation
- ✅ **Error Handling**: Specific exception handling with logging

#### 2. **requirements.txt** - Python Dependencies
```
flask==2.3.3
requests==2.31.0
python-dotenv==1.0.0
```

#### 3. **Dockerfile** - Container Environment
Provides a reproducible container setup for testing. Build and run:
```bash
docker build -t security-test .
docker run -it security-test
```

#### 4. **setup.sh** (Linux/macOS)
Automated setup script that:
- Creates a Python virtual environment
- Installs all dependencies
- Creates a `.env` file template

```bash
chmod +x setup.sh
./setup.sh
```

#### 5. **setup.bat** (Windows)
Windows equivalent of setup.sh with the same functionality.

```cmd
setup.bat
```

#### 6. **auto_test.py** - Automated Security Testing
The core testing script that:
- Scans `inputs.py` for security vulnerabilities
- Compares with fixes in `revised_programme.py`
- Generates JSON output with vulnerability mappings
- Saves results to `result.json`

**Detects:**
- Hardcoded secrets (API keys, passwords, JWT tokens)
- SQL injection patterns
- Command injection vulnerabilities
- SSRF attack vectors
- Unsafe deserialization (eval usage)
- Debug mode in production
- Missing input validation
- Insufficient error handling

**Output Format (JSON):**
```json
{
  "results": [
    {
      "type": "Secret Exposure",
      "original": "THIRD_PARTY_API_KEY = \"sk_live_1234567890abcdef\"",
      "fixed": "THIRD_PARTY_API_KEY = os.getenv(\"THIRD_PARTY_API_KEY\")"
    },
    {
      "type": "SQL Injection",
      "original": "query = f\"SELECT id, name, email FROM users WHERE name = '{username}'\"",
      "fixed": "cursor.execute(query, (username,))"
    }
  ]
}
```

#### 7. **run_test.sh** (Linux/macOS) - One-Click Testing
All-in-one script that:
- Sets up virtual environment
- Installs dependencies
- Runs the security tests
- Outputs results

```bash
chmod +x run_test.sh
./run_test.sh
```

#### 8. **run_test.bat** (Windows) - One-Click Testing
Windows version of the one-click test runner.

```cmd
run_test.bat
```

### 🚀 Quick Start

#### Option 1: Windows (One-Click)
```cmd
run_test.bat
```

#### Option 2: Linux/macOS (One-Click)
```bash
chmod +x run_test.sh
./run_test.sh
```

#### Option 3: Docker
```bash
docker build -t security-test .
docker run -it security-test
```

#### Option 4: Manual Setup
```bash
# Setup (choose based on your OS)
./setup.sh          # Linux/macOS
setup.bat           # Windows

# Activate virtual environment
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Run tests
python auto_test.py
```

### 📊 Output Files

After running the tests, you'll get:

1. **Console Output**: Displays all found vulnerabilities and their fixes
2. **result.json**: JSON file containing the structured test results

### 🔒 Security Vulnerabilities Detected

| Type | Original | Fixed |
|------|----------|-------|
| **Secret Exposure** | Hardcoded in source | `os.getenv()` from `.env` |
| **SQL Injection** | f-string concatenation | Parameterized queries |
| **Command Injection** | `os.system(f"...")` | `subprocess.run([...])` |
| **SSRF** | No URL validation | URL parsing and hostname blocking |
| **Unsafe Deserialization** | `eval(config_str)` | `json.loads(config_str)` |
| **Debug Mode** | `debug=True` | `debug=False` |
| **Input Validation** | No checks | Length and character validation |
| **Error Handling** | Broad `except Exception` | Specific exception types |

### 📝 Configuration

Create a `.env` file in the project root:
```
THIRD_PARTY_API_KEY=your_api_key_here
DB_PASSWORD=your_password_here
JWT_SECRET=your_secret_here
```

**Note**: This file should never be committed to version control. Add to `.gitignore`.

### ✨ Key Improvements

**Before (inputs.py):**
```python
# ❌ Secret exposed
THIRD_PARTY_API_KEY = "sk_live_1234567890abcdef"

# ❌ SQL injection vulnerability
query = f"SELECT id, name, email FROM users WHERE name = '{username}'"

# ❌ Command injection
os.system(f"tar -czf backup.tar.gz {filename}")

# ❌ SSRF risk
res = requests.get(url)

# ❌ Unsafe eval
return eval(config_str)
```

**After (revised_programme.py):**
```python
# ✅ Secret from environment
THIRD_PARTY_API_KEY = os.getenv("THIRD_PARTY_API_KEY")

# ✅ Parameterized query
cursor.execute(query, (username,))

# ✅ Subprocess with array (no shell interpretation)
subprocess.run(['tar', '-czf', 'backup.tar.gz', filename])

# ✅ URL validation before request
parsed = urlparse(url)
if parsed.scheme not in allowed_schemes:
    raise ValueError(f"Scheme not allowed")

# ✅ Safe JSON parsing only
return json.loads(config_str)
```

### 🛠️ Dependencies

- **Flask**: Web framework
- **requests**: HTTP client library
- **python-dotenv**: Environment variable management
- **Python 3.8+**: Required runtime

### 📦 Installation Verification

After setup, verify installation:
```bash
python -c "import flask; import requests; import dotenv; print('All dependencies installed!')"
```

### 🐛 Troubleshooting

**Issue**: "Python not found"
- **Solution**: Install Python 3.8+ from python.org

**Issue**: Virtual environment activation fails
- **Solution**: Manually create: `python -m venv venv`

**Issue**: Missing dependencies
- **Solution**: Run: `pip install -r requirements.txt`

**Issue**: Permission denied on setup.sh
- **Solution**: Run: `chmod +x setup.sh` then `./setup.sh`

### 📄 License

This security testing package is provided for educational and evaluation purposes.

### 👨‍💻 Author Notes

This package demonstrates best practices for:
- Secure credential management
- Input validation and sanitization
- Parameterized database queries
- Safe subprocess execution
- SSRF prevention
- Secure deserialization
- Production-ready error handling
- Comprehensive security testing

---

**Last Updated**: 2025-11-25
**Version**: 1.0.0
