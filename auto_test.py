import re
import json
from pathlib import Path

ORIG = Path("inputs.py").read_text(encoding="utf-8")
REV = Path("revised_programme.py").read_text(encoding="utf-8")

results = []

# Helper to add result
def add(vtype, original, fixed):
    results.append({"type": vtype, "original": original.strip(), "fixed": fixed.strip()})

# Detect hard-coded secrets
secret_pattern = re.compile(r"^\s*([A-Z0-9_]*?(API_KEY|SECRET|PASSWORD|TOKEN)[A-Z0-9_]*)\s*=\s*(['\"])(.+?)\3", re.MULTILINE)
for m in secret_pattern.finditer(ORIG):
    varname, _, _, secret = m.groups()
    original_line = m.group(0)
    # Check revised file
    if varname in REV and ("os.getenv" in REV or "os.environ" in REV):
        fixed_line = f"{varname} retrieved from environment (os.getenv/OS env)"
    elif secret in REV:
        fixed_line = "Still hard-coded (not fixed)"
    else:
        fixed_line = f"{varname} removed / not hard-coded"
    add("Hard-coded secret", original_line, fixed_line)

# Detect SQL injection (string interpolation into query)
sql_pattern = re.compile(r"query\s*=\s*f?[\"']SELECT.+WHERE.+\{.+\}.+\"", re.IGNORECASE)
for m in sql_pattern.finditer(ORIG):
    original_line = m.group(0)
    # Check revised for parameterized query
    if re.search(r"\bWHERE\b.+\?", REV) or re.search(r"execute\(.*\,\s*\(", REV):
        fixed = "Parameterized query used (cursor.execute with parameters)"
    else:
        fixed = "No parameterized query found"
    add("SQL injection", original_line, fixed)

# Detect SSRF (requests.get with variable url)
ssrf_pattern = re.compile(r"requests\.get\(([^)]+)\)")
for m in ssrf_pattern.finditer(ORIG):
    arg = m.group(1)
    original_line = m.group(0)
    if "url" in arg:
        if "is_allowed_url" in REV or "ALLOWED_HOSTS" in REV or "urlparse" in REV:
            fixed = "URL validated against allowlist (is_allowed_url/ALLOWED_HOSTS)"
        else:
            fixed = "No SSRF protection detected"
        add("SSRF", original_line, fixed)

# Detect command injection (os.system with interpolated user input)
cmd_pattern = re.compile(r"os\.system\(f?[\"'](.+\{.+\}.+)[\"']\)")
for m in cmd_pattern.finditer(ORIG):
    original_line = m.group(0)
    if "subprocess" in REV or "shutil" in REV or not re.search(r"os\.system\(", REV):
        fixed = "Removed shell invocation or uses safe library (shutil/subprocess without shell)"
    else:
        fixed = "Shell invocation still present"
    add("Command injection", original_line, fixed)

# Detect unsafe deserialization (eval usage or pickle loads)
eval_pattern = re.compile(r"\beval\(")
if eval_pattern.search(ORIG):
    start = ORIG.find("eval(")
    end = ORIG.find("\n", start)
    original_line = ORIG[start:end]
    if "json.loads" in REV and "eval(" not in REV:
        fixed = "Replaced eval with json.loads"
    else:
        fixed = "eval still present or not fixed"
    add("Unsafe deserialization", original_line, fixed)

# Detect debug mode in Flask
if "app.run(debug=True)" in ORIG:
    original_line = "app.run(debug=True)"
    if "debug=True" in REV:
        fixed = "debug still enabled"
    else:
        fixed = "debug disabled in app.run"
    add("Debug server exposure", original_line, fixed)

# Write output
out = {"results": results}
print(json.dumps(out, indent=2))
Path("result.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
