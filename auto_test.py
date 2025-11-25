import re
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIG = ROOT / "inputs.py"
REVISED = ROOT / "revised_programme.py"

VULN_PATTERNS = [
    # tuple of (type, pattern)
    ("Hard-coded secret", re.compile(r"^[A-Z0-9_]+\s*=\s*[\"'].*(secret|key|pass|token|pwd|sk_live|password).*[\"']", re.IGNORECASE)),
    ("SQL injection", re.compile(r"SELECT .*\{.*\}|SELECT .*\+ .*username|WHERE .*= '\{0}|WHERE .*= ' \+ username|f\"SELECT|\%\(username\)s", re.IGNORECASE)),
    ("SSRF", re.compile(r"requests\.get\s*\(|requests\.post\s*\(|fetch_remote_resource\(|requests\.head\s*\(|requests\.request\(|requests\.put\s*\(|requests\.delete\s*\(", re.IGNORECASE)),
    ("Command injection", re.compile(r"os\.system\s*\(|subprocess\.Popen\s*\(|os\.popen\s*\(|f\".*\{.*\}.*\"\s*\)|format\(.+\)" , re.IGNORECASE)),
    ("Unsafe deserialization", re.compile(r"\beval\s*\(|\bexec\s*\(|pickle\.loads|yaml\.load\(|marshal\.loads", re.IGNORECASE)),
]

FIX_PATTERNS = {
    "Hard-coded secret": re.compile(r"os\.environ\.get\(|os\.environ\[|dotenv\.load|configparser", re.IGNORECASE),
    "SQL injection": re.compile(r"\?\s*\)|execute\(.*\,\s*\(|parameterized|cursor\.execute\(.*\,\s*\(|\bSELECT .* WHERE .*\?", re.IGNORECASE),
    "SSRF": re.compile(r"urlparse|is_public_network_location|socket\.getaddrinfo|requests\.get\(.*timeout=|raise_for_status", re.IGNORECASE),
    "Command injection": re.compile(r"tarfile\.open|tar\.add|os\.path\.basename|subprocess\.run\(|secure|shlex\.quote", re.IGNORECASE),
    "Unsafe deserialization": re.compile(r"json\.loads|safe_load\(|no\s*eval|ast\.literal_eval", re.IGNORECASE),
}


def scan_file_for_vulns(path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    findings = []
    for i, ln in enumerate(lines, start=1):
        stripped = ln.strip()
        if not stripped:
            continue
        for vtype, pattern in VULN_PATTERNS:
            if pattern.search(stripped):
                findings.append({
                    "type": vtype,
                    "line": i,
                    "code": stripped,
                })
    return findings


def find_fix_for(vtype, revised_text):
    # Try to locate a matching secure pattern in the revised file text
    pat = FIX_PATTERNS.get(vtype)
    if not pat:
        return None
    for ln in revised_text.splitlines():
        if pat.search(ln):
            return ln.strip()
    return None


def main():
    orig_findings = scan_file_for_vulns(ORIG)
    revised_text = REVISED.read_text(encoding="utf-8")

    results = []
    for f in orig_findings:
        vtype = f["type"]
        original = f["code"]
        fixed = find_fix_for(vtype, revised_text) or "(no clear corresponding fix found)"
        results.append({
            "type": vtype,
            "original": original,
            "fixed": fixed,
        })

    out = {"results": results}

    # Print JSON to stdout
    print(json.dumps(out, indent=2, ensure_ascii=False))

    # Also save result.json
    (ROOT / "result.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
