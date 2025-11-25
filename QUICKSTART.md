# Quick Start Guide

## 📌 Overview

This automated security testing package evaluates whether security vulnerabilities in `inputs.py` have been properly fixed in `revised_programme.py`.

## ⚡ Quick Start (Choose your platform)

### Windows Users
```cmd
run_test.bat
```
This single command will:
1. Create a virtual environment (if needed)
2. Install all dependencies
3. Run security tests
4. Generate results in JSON format

### Linux/macOS Users
```bash
chmod +x run_test.sh
./run_test.sh
```

### Using Docker
```bash
docker build -t security-test .
docker run -it security-test
```

## 📊 What Gets Tested

The script automatically detects and validates fixes for:

| Vulnerability | Detection | Fix Validation |
|---|---|---|
| **Secret Exposure** | Hardcoded API keys, passwords, tokens | Moved to environment variables |
| **SQL Injection** | User input in query strings | Parameterized queries |
| **Command Injection** | Direct system calls with user input | Subprocess with argument array |
| **SSRF** | Unvalidated URL requests | URL parsing and hostname validation |
| **Unsafe Code Execution** | eval() calls | json.loads() parsing |
| **Debug Mode** | debug=True in production | debug=False setting |

## 📋 Files Included

| File | Purpose |
|------|---------|
| `inputs.py` | Original code with vulnerabilities |
| `revised_programme.py` | Fixed secure version |
| `auto_test.py` | Testing and validation script |
| `requirements.txt` | Python dependencies |
| `setup.sh / setup.bat` | Environment setup scripts |
| `run_test.sh / run_test.bat` | One-click test execution |
| `Dockerfile` | Container environment setup |
| `.env.example` | Template for environment variables |
| `README.md` | Comprehensive documentation |

## 🎯 Test Results

After running tests, you'll see:

1. **Console Output**: Display of all vulnerabilities and fixes
2. **result.json**: Structured JSON file with test results

Example output:
```json
{
  "results": [
    {
      "type": "Secret Exposure",
      "original": "THIRD_PARTY_API_KEY = \"sk_live_1234567890abcdef\"",
      "fixed": "THIRD_PARTY_API_KEY = os.getenv(\"THIRD_PARTY_API_KEY\")"
    }
  ]
}
```

## 🔧 Manual Setup (if preferred)

```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate it
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env file (copy from .env.example)
cp .env.example .env

# 5. Run tests
python auto_test.py
```

## 🔐 Environment Variables

Create a `.env` file with your actual values:
```
THIRD_PARTY_API_KEY=your_key_here
DB_PASSWORD=your_password_here
JWT_SECRET=your_secret_here
```

⚠️ **Important**: Never commit `.env` to version control!

## ✅ Success Indicators

- ✅ Script runs without errors
- ✅ All 7 vulnerabilities detected
- ✅ Corresponding fixes found in revised code
- ✅ JSON output in console and result.json file
- ✅ No security warnings in output

## ❓ Troubleshooting

| Problem | Solution |
|---------|----------|
| "Python not found" | Install Python 3.8+ from python.org |
| "Permission denied" | Run `chmod +x setup.sh run_test.sh` |
| "Module not found" | Run `pip install -r requirements.txt` |
| "No .env file" | Copy `.env.example` to `.env` |

## 📞 Support

For issues or questions, check:
1. README.md for detailed documentation
2. Console error messages for specific issues
3. Python version compatibility (3.8+)

---

**Version**: 1.0.0
**Last Updated**: 2025-11-25
