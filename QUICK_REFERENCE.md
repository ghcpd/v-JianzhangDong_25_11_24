# Quick Reference Guide

## 🎯 What This Package Does

Automatically validates that security vulnerabilities in Python code have been properly fixed.

## ⚡ Usage

### Windows (One Command)
```batch
run_test.bat
```

### Linux/macOS (One Command)
```bash
./run_test.sh
```

## 📊 What Gets Tested

| # | Vulnerability Type | Detection Method |
|---|-------------------|------------------|
| 1 | Hard-coded Secrets | Pattern matching for secret assignments |
| 2 | SQL Injection | Detection of f-string/concatenation in queries |
| 3 | SSRF | URL validation and allowlist checking |
| 4 | Command Injection | Detection of os.system with variables |
| 5 | Unsafe eval() | Detection of eval() usage |

## 📁 Input Files

- `inputs.py` - Original code with vulnerabilities
- `revised_programme.py` - Fixed secure code

## 📤 Output

- **Console**: JSON printed to stdout
- **File**: `result.json` saved in current directory

## 🔍 Example Output

```json
{
  "results": [
    {
      "type": "SQL Injection",
      "original": "query = f\"SELECT ... WHERE name = '{username}'\"",
      "fixed": "query = \"SELECT ... WHERE name = ?\" | cursor.execute(query, (username,))"
    }
  ]
}
```

## 🛠 Manual Execution

```bash
python auto_test.py
```

## 🐳 Docker

```bash
docker build -t security-test .
docker run --rm security-test
```

## ✅ Success Indicators

- Exit code 0
- JSON output printed
- `result.json` created
- "✓ Testing complete!" message

## ❌ Common Issues

| Issue | Solution |
|-------|----------|
| "Python not found" | Install Python 3.8+ |
| "File not found" | Run from correct directory |
| "Module not found" | Run `setup.bat` or `setup.sh` first |

## 📞 Need Help?

1. Check `README.md` for detailed instructions
2. Verify all files exist: `inputs.py`, `revised_programme.py`, `auto_test.py`
3. Ensure Python 3.8+ is installed
4. Run setup script before test script

## 🎓 Extending the Tests

Add new detection methods to `auto_test.py` in the `SecurityTester` class:

```python
def detect_new_vulnerability(self):
    """Detect new vulnerability type."""
    # Your detection logic here
    self.results.append({
        "type": "Vulnerability Name",
        "original": "...",
        "fixed": "..."
    })
```

Then call it in `run_all_tests()`:
```python
def run_all_tests(self):
    self.detect_hardcoded_secrets()
    # ... other tests ...
    self.detect_new_vulnerability()  # Add here
```

---

**Version**: 1.0  
**Last Updated**: 2025-11-24
