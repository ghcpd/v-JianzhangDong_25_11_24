"""
Automated vulnerability comparer between inputs.py (original) and revised_programme.py (repaired).
Outputs a JSON object to stdout and writes result.json in the CWD.
"""
import ast
import difflib
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

ORIGINAL_FILE = Path("inputs.py")
REVISED_FILE = Path("revised_programme.py")


# --- Detection helpers ---

def _line(lines: List[str], lineno: int) -> str:
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].rstrip()
    return ""


def detect_hardcoded_secrets(tree: ast.AST, lines: List[str]) -> List[Dict[str, Any]]:
    findings = []
    secret_pattern = re.compile(r"(password|secret|token|key|api_key|jwt)", re.IGNORECASE)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and secret_pattern.search(target.id):
                    if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                        findings.append({
                            "type": "Hard-coded secret",
                            "line": node.lineno,
                            "original": _line(lines, node.lineno)
                        })
                    elif isinstance(node.value, ast.JoinedStr):
                        findings.append({
                            "type": "Hard-coded secret",
                            "line": node.lineno,
                            "original": _line(lines, node.lineno)
                        })
    return findings


def _is_string_concat(node: ast.AST) -> bool:
    return isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod))


def detect_sql_injection(tree: ast.AST, lines: List[str]) -> List[Dict[str, Any]]:
    findings = []
    insecure_vars = set()

    def _is_insecure_query(node: ast.AST) -> bool:
        if isinstance(node, ast.JoinedStr):
            return True
        if _is_string_concat(node):
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
            return True
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if "{'" in node.value or "{}" in node.value or "%s" in node.value:
                return True
        return False

    # Pre-pass to collect variables assigned insecure query strings
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            if _is_insecure_query(node.value):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        insecure_vars.add(target.id)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            func_name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
            if func_name == "execute" and node.args:
                arg0 = node.args[0]
                unsafe = False
                if _is_insecure_query(arg0):
                    unsafe = True
                elif isinstance(arg0, ast.Name) and arg0.id in insecure_vars:
                    unsafe = True
                if unsafe:
                    findings.append({
                        "type": "SQL injection",
                        "line": node.lineno,
                        "original": _line(lines, node.lineno)
                    })
    return findings


def detect_ssrf(tree: ast.AST, lines: List[str]) -> List[Dict[str, Any]]:
    findings = []
    http_methods = {"get", "post", "put", "delete", "head", "options"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr.lower() in http_methods:
                if getattr(func.value, "id", None) == "requests":
                    if node.args:
                        url_arg = node.args[0]
                        if not isinstance(url_arg, ast.Constant):
                            findings.append({
                                "type": "SSRF",
                                "line": node.lineno,
                                "original": _line(lines, node.lineno)
                            })
    return findings


def detect_command_injection(tree: ast.AST, lines: List[str]) -> List[Dict[str, Any]]:
    findings = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            func_name = getattr(func, "attr", None) if isinstance(func, ast.Attribute) else getattr(func, "id", None)
            module_name = getattr(func, "value", None)
            module_id = getattr(module_name, "id", None) if module_name else None

            if module_id == "os" and func_name == "system":
                findings.append({
                    "type": "Command injection",
                    "line": node.lineno,
                    "original": _line(lines, node.lineno)
                })
            elif module_id == "subprocess" and func_name in {"run", "call", "Popen"}:
                # shell=True or dynamically built command
                shell_true = any(isinstance(kw, ast.keyword) and kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True for kw in node.keywords)
                dynamic_cmd = node.args and not isinstance(node.args[0], ast.List) and not isinstance(node.args[0], ast.Constant)
                if shell_true or dynamic_cmd:
                    findings.append({
                        "type": "Command injection",
                        "line": node.lineno,
                        "original": _line(lines, node.lineno)
                    })
    return findings


def detect_unsafe_deserialization(tree: ast.AST, lines: List[str]) -> List[Dict[str, Any]]:
    findings = []
    unsafe_funcs = {"eval", "exec"}
    unsafe_modules = {"pickle", "yaml", "dill", "marshal", "jsonpickle"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            # eval/exec
            if isinstance(func, ast.Name) and func.id in unsafe_funcs:
                findings.append({
                    "type": "Unsafe deserialization",
                    "line": node.lineno,
                    "original": _line(lines, node.lineno)
                })
            # module.loads/load
            if isinstance(func, ast.Attribute):
                mod = getattr(func.value, "id", None)
                if mod in unsafe_modules and func.attr in {"load", "loads"}:
                    # yaml.safe_load is safe; mark only yaml.load without SafeLoader
                    if mod == "yaml":
                        has_loader_kw = any(isinstance(kw, ast.keyword) and kw.arg == "Loader" for kw in node.keywords)
                        safe_loader = any(isinstance(kw, ast.keyword) and kw.arg == "Loader" and getattr(kw.value, "id", "") == "SafeLoader" for kw in node.keywords)
                        if has_loader_kw and safe_loader:
                            continue
                    findings.append({
                        "type": "Unsafe deserialization",
                        "line": node.lineno,
                        "original": _line(lines, node.lineno)
                    })
    return findings


def detect_debug_mode(tree: ast.AST, lines: List[str]) -> List[Dict[str, Any]]:
    findings = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            func = node.func
            if func.attr == "run" and getattr(func.value, "id", None) == "app":
                for kw in node.keywords:
                    if kw.arg == "debug" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        findings.append({
                            "type": "Debug mode enabled",
                            "line": node.lineno,
                            "original": _line(lines, node.lineno)
                        })
    return findings


DETECTORS = [
    detect_hardcoded_secrets,
    detect_sql_injection,
    detect_ssrf,
    detect_command_injection,
    detect_unsafe_deserialization,
    detect_debug_mode,
]


# --- Mapping helpers ---

def build_line_map(old_lines: List[str], new_lines: List[str]):
    sm = difflib.SequenceMatcher(a=old_lines, b=new_lines, autojunk=False)
    line_map = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                line_map[i1 + offset + 1] = j1 + offset + 1
        elif tag in ("replace", "delete"):
            old_block = old_lines[i1:i2]
            new_block = new_lines[j1:j2] if tag == "replace" else new_lines[j1:j1]
            for idx, old_line in enumerate(old_block):
                best_score, best_line = 0.0, None
                for nidx, new_line in enumerate(new_block):
                    score = difflib.SequenceMatcher(a=old_line, b=new_line).ratio()
                    if score > best_score:
                        best_score, best_line = score, j1 + nidx + 1
                if best_line is not None and best_score > 0.4:
                    line_map[i1 + idx + 1] = best_line
        # inserts don't map
    return line_map


def find_best_match_line(content: str, new_lines: List[str]) -> Optional[int]:
    matches = difflib.get_close_matches(content, new_lines, n=1, cutoff=0.4)
    if matches:
        match = matches[0]
        return new_lines.index(match) + 1
    return None


# --- Main logic ---

def main():
    if not ORIGINAL_FILE.exists():
        raise FileNotFoundError(f"Missing {ORIGINAL_FILE}")
    if not REVISED_FILE.exists():
        raise FileNotFoundError(f"Missing {REVISED_FILE}")

    original_text = ORIGINAL_FILE.read_text(encoding="utf-8")
    revised_text = REVISED_FILE.read_text(encoding="utf-8")
    original_lines = original_text.splitlines()
    revised_lines = revised_text.splitlines()

    tree = ast.parse(original_text)

    findings: List[Dict[str, Any]] = []
    seen = set()
    for detector in DETECTORS:
        for finding in detector(tree, original_lines):
            key = (finding["type"], finding["line"], finding["original"])
            if key not in seen:
                seen.add(key)
                findings.append(finding)

    line_map = build_line_map(original_lines, revised_lines)

    results = []
    for f in findings:
        orig_line_no = f["line"]
        fixed_line_no = line_map.get(orig_line_no)
        if fixed_line_no is None:
            fixed_line_no = find_best_match_line(f["original"], revised_lines)
        fixed_line = _line(revised_lines, fixed_line_no) if fixed_line_no else ""
        results.append({
            "type": f["type"],
            "original": f["original"],
            "fixed": fixed_line
        })

    output = {"results": results}
    print(json.dumps(output, indent=2))
    Path("result.json").write_text(json.dumps(output, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
