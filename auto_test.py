import ast
import json
import re
from typing import List, Dict


def read_source(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


# Helpers to parse AST and find vulnerable patterns
class Vulnerability:
    def __init__(self, vtype: str, original: str, lineno: int):
        self.type = vtype
        self.original = original
        self.lineno = lineno
        self.fixed = None

    def to_dict(self):
        return {"type": self.type, "original": self.original, "fixed": self.fixed or ""}


def find_hardcoded_secrets(source: str) -> List[Vulnerability]:
    tree = ast.parse(source)
    vulns = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            # only simple names
            if len(node.targets) != 1:
                continue
            target = node.targets[0]
            if isinstance(target, ast.Name):
                name = target.id
                if re.search(r"(KEY|SECRET|PASSWORD)", name, re.IGNORECASE) and name.isupper():
                    if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                        line = get_source_segment(source, node.lineno)
                        vulns.append(Vulnerability("hard-coded secret", line, node.lineno))
    return vulns


def find_sql_injection(source: str) -> List[Vulnerability]:
    tree = ast.parse(source)
    vulns = []

    # find SQL string construction via f-strings or string concatenation
    for node in ast.walk(tree):
        # f-strings
        if isinstance(node, ast.JoinedStr):
            s = ast.get_source_segment(source, node)
            if s and re.search(r"SELECT .* WHERE .*", s, re.IGNORECASE):
                # check if variable includes user-supplied variable
                vuln_line = get_source_segment(source, node.lineno)
                vulns.append(Vulnerability("sql injection (f-string)", vuln_line, node.lineno))
        # string concat
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = getattr(node, 'left', None)
            right = getattr(node, 'right', None)
            if isinstance(left, (ast.Str, ast.Constant)) or isinstance(right, (ast.Str, ast.Constant)):
                combined = ast.get_source_segment(source, node)
                if combined and re.search(r"SELECT .* WHERE .*" , combined, re.IGNORECASE):
                    vuln_line = get_source_segment(source, node.lineno)
                    vulns.append(Vulnerability("sql injection (string concat)", vuln_line, node.lineno))

    # find cursor.execute(query) usage without params
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and hasattr(node.func, 'attr') and node.func.attr == 'execute':
            args = node.args
            if len(args) == 1:
                # single arg implies possible sql injection if arg is built from name or fstring
                vuln_line = get_source_segment(source, node.lineno)
                vulns.append(Vulnerability("sql execution without param", vuln_line, node.lineno))
    return vulns


def find_ssrf(source: str) -> List[Vulnerability]:
    tree = ast.parse(source)
    vulns = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            # requests.get/post
            func = node.func
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == 'requests':
                if func.attr in ('get', 'post'):
                    # if first arg is from a variable or request.json
                    if node.args:
                        arg0 = node.args[0]
                        if not isinstance(arg0, ast.Constant):
                            vuln_line = get_source_segment(source, node.lineno)
                            vulns.append(Vulnerability("ssrf (unvalidated requests call)", vuln_line, node.lineno))
    return vulns


def find_command_injection(source: str) -> List[Vulnerability]:
    tree = ast.parse(source)
    vulns = []
    for node in ast.walk(tree):
        # os.system with variable parts
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == 'os' and node.func.attr == 'system':
                if node.args:
                    arg0 = node.args[0]
                    if not isinstance(arg0, ast.Constant):
                        vuln_line = get_source_segment(source, node.lineno)
                        vulns.append(Vulnerability("command injection (os.system)", vuln_line, node.lineno))
        # subprocess with shell=True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if (isinstance(node.func.value, ast.Name) and node.func.value.id == 'subprocess' and node.func.attr in ('run', 'Popen')):
                for kw in node.keywords:
                    if kw.arg == 'shell' and isinstance(kw.value, ast.Constant) and kw.value.value:
                        vuln_line = get_source_segment(source, node.lineno)
                        vulns.append(Vulnerability("command injection (subprocess shell=True)", vuln_line, node.lineno))
    return vulns


def find_unsafe_deserialization(source: str) -> List[Vulnerability]:
    tree = ast.parse(source)
    vulns = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'eval':
            vuln_line = get_source_segment(source, node.lineno)
            vulns.append(Vulnerability("unsafe deserialization (eval)", vuln_line, node.lineno))
        # pickle.loads
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == 'pickle' and node.func.attr == 'loads':
                vuln_line = get_source_segment(source, node.lineno)
                vulns.append(Vulnerability("unsafe deserialization (pickle.loads)", vuln_line, node.lineno))
        # yaml.load without safe_load
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == 'yaml' and node.func.attr == 'load':
                vuln_line = get_source_segment(source, node.lineno)
                vulns.append(Vulnerability("unsafe deserialization (yaml.load)", vuln_line, node.lineno))
    return vulns


def get_source_segment(source: str, lineno: int) -> str:
    lines = source.splitlines()
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def find_fixes(vulns: List[Vulnerability], original_src: str, revised_src: str) -> List[Dict]:
    results = []
    for v in vulns:
        v_fixed = None
        if v.type == 'hard-coded secret':
            # try to find same variable name assigned to os.getenv or not a string constant
            m = re.match(r"^([A-Z0-9_]+)\s*=\s*.*", v.original)
            if m:
                varname = m.group(1)
                # search in revised for assignments to this var
                pattern = rf"^{varname}\s*=\s*(.*)"
                for line in revised_src.splitlines():
                    if re.match(pattern, line):
                        if 'os.getenv' in line or 'os.environ' in line or ('"' not in line and "'" not in line):
                            v_fixed = line.strip()
                            break
                if not v_fixed:
                    # maybe they removed the literal and use environment elsewhere
                    if 'os.getenv' in revised_src or 'os.environ' in revised_src:
                        v_fixed = 'secrets retrieved from environment (os.getenv/os.environ)'

        elif 'sql' in v.type:
            # look for cursor.execute with params or ? placeholder
            # Find candidate cursor.execute with params in revised
            if re.search(r"cursor\.execute\s*\(.*\,.*\)", revised_src):
                # get the line
                for line in revised_src.splitlines():
                    if re.search(r"cursor\.execute\s*\(.*\,.*\)", line):
                        v_fixed = line.strip()
                        break
            elif '?' in revised_src:
                for line in revised_src.splitlines():
                    if '?' in line and 'SELECT' in line:
                        v_fixed = line.strip()
                        break

        elif 'ssrf' in v.type:
            # look for is_safe_url or validators.url usage in revised
            if 'is_safe_url' in revised_src or 'validators' in revised_src or 'urlparse' in revised_src:
                # find call site of requests.get followed by is_safe_url check
                for i, line in enumerate(revised_src.splitlines()):
                    if 'is_safe_url(' in line:
                        v_fixed = 'is_safe_url used to validate URL'
                        break
                    if 'validators.url' in line:
                        v_fixed = 'validators.url used to validate URL'
                        break

        elif 'command injection' in v.type:
            # check for shutil.make_archive or subprocess.run with list args
            if 'shutil.make_archive' in revised_src:
                for line in revised_src.splitlines():
                    if 'shutil.make_archive' in line:
                        v_fixed = line.strip()
                        break
            elif 'subprocess.run' in revised_src and 'shell=False' in revised_src:
                for line in revised_src.splitlines():
                    if 'subprocess.run' in line and 'shell=False' in line:
                        v_fixed = line.strip()
                        break
            else:
                # maybe os.system removed
                if 'os.system' not in revised_src:
                    v_fixed = 'command executed safely or removed (no os.system or subprocess shell usage)'

        elif 'unsafe deserialization' in v.type:
            # search for json.loads or ast.literal_eval
            if 'json.loads' in revised_src:
                for line in revised_src.splitlines():
                    if 'json.loads' in line:
                        v_fixed = line.strip()
                        break
            if not v_fixed and 'ast.literal_eval' in revised_src:
                v_fixed = 'ast.literal_eval used instead of eval'

        if not v_fixed:
            # leave blank, not fixed
            v_fixed = ''
        v.fixed = v_fixed
        results.append(v.to_dict())
    return results


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Auto-test for security fixes in Python programs')
    parser.add_argument('--original', default='inputs.py')
    parser.add_argument('--revised', default='revised_programme.py')
    args = parser.parse_args()

    original_src = read_source(args.original)
    revised_src = read_source(args.revised)

    vulns = []
    vulns += find_hardcoded_secrets(original_src)
    vulns += find_sql_injection(original_src)
    vulns += find_ssrf(original_src)
    vulns += find_command_injection(original_src)
    vulns += find_unsafe_deserialization(original_src)

    results = find_fixes(vulns, original_src, revised_src)
    out = {"results": results}

    print(json.dumps(out, indent=2))
    with open('result.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2)


if __name__ == '__main__':
    main()
