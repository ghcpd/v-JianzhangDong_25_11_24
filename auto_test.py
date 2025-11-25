#!/usr/bin/env python3
"""
Automated Security Test Script
Validates whether the revised Python program has correctly fixed all vulnerabilities
from the original program.
"""

import re
import json
import sys
from pathlib import Path


class SecurityTester:
    def __init__(self, original_file, revised_file):
        self.original_file = original_file
        self.revised_file = revised_file
        self.results = []
        
        # Read file contents
        with open(original_file, 'r', encoding='utf-8') as f:
            self.original_content = f.read()
            self.original_lines = f.readlines()
        
        with open(revised_file, 'r', encoding='utf-8') as f:
            self.revised_content = f.read()
            self.revised_lines = f.readlines()
    
    def detect_hardcoded_secrets(self):
        """Detect hard-coded secrets in the original and verify they're fixed."""
        # Pattern for hard-coded secrets
        secret_patterns = [
            (r'THIRD_PARTY_API_KEY\s*=\s*["\']sk_live_\w+["\']', 
             'Hard-coded API Key'),
            (r'DB_PASSWORD\s*=\s*["\']password\d+["\']', 
             'Hard-coded Database Password'),
            (r'JWT_SECRET\s*=\s*["\']my_jwt_secret_key["\']', 
             'Hard-coded JWT Secret'),
        ]
        
        for pattern, vuln_type in secret_patterns:
            original_match = re.search(pattern, self.original_content)
            if original_match:
                original_stmt = original_match.group(0).strip()
                
                # Check if it's fixed in revised (using environment variables)
                var_name = original_stmt.split('=')[0].strip()
                env_pattern = rf'{re.escape(var_name)}\s*=\s*os\.environ\.get\('
                
                revised_match = re.search(env_pattern, self.revised_content)
                if revised_match:
                    # Find the full line
                    for line in self.revised_lines:
                        if var_name in line and 'os.environ.get' in line:
                            fixed_stmt = line.strip()
                            break
                    else:
                        fixed_stmt = "Secret moved to environment variables"
                    
                    self.results.append({
                        "type": vuln_type,
                        "original": original_stmt,
                        "fixed": fixed_stmt
                    })
    
    def detect_sql_injection(self):
        """Detect SQL injection vulnerabilities."""
        # Pattern for string formatting in SQL
        sql_injection_pattern = r'query\s*=\s*f?["\']SELECT.*WHERE.*=\s*[\'"]?\{.*\}[\'"]?["\']'
        
        original_match = re.search(sql_injection_pattern, self.original_content)
        if original_match:
            original_stmt = original_match.group(0).strip()
            
            # Check for parameterized query in revised
            param_query_pattern = r'query\s*=\s*["\']SELECT.*WHERE.*=\s*\?["\']'
            revised_match = re.search(param_query_pattern, self.revised_content)
            
            if revised_match:
                fixed_stmt = revised_match.group(0).strip()
                
                # Also check for execute with parameters
                execute_pattern = r'cursor\.execute\(query,\s*\([^)]+\)\)'
                execute_match = re.search(execute_pattern, self.revised_content)
                if execute_match:
                    fixed_stmt += " | " + execute_match.group(0).strip()
                
                self.results.append({
                    "type": "SQL Injection",
                    "original": original_stmt,
                    "fixed": fixed_stmt
                })
    
    def detect_ssrf(self):
        """Detect Server-Side Request Forgery vulnerabilities."""
        # Check if original has unvalidated requests.get
        func_pattern = r'def fetch_remote_resource\([^)]+\):(.*?)(?=\ndef|\nclass|\Z)'
        
        original_match = re.search(func_pattern, self.original_content, re.DOTALL)
        if original_match:
            func_body = original_match.group(1)
            
            # Check if URL is used directly without validation
            if 'requests.get(url)' in func_body:
                original_stmt = "res = requests.get(url)"
                
                # Check for validation in revised
                revised_match = re.search(func_pattern, self.revised_content, re.DOTALL)
                if revised_match:
                    revised_body = revised_match.group(1)
                    
                    # Look for URL validation
                    if 'urlparse' in revised_body and 'allowed_domains' in revised_body:
                        fixed_stmt = "URL validated against allowlist before requests.get()"
                        
                        self.results.append({
                            "type": "SSRF (Server-Side Request Forgery)",
                            "original": original_stmt,
                            "fixed": fixed_stmt
                        })
    
    def detect_command_injection(self):
        """Detect command injection vulnerabilities."""
        # Pattern for os.system with variable
        cmd_injection_pattern = r'os\.system\(f?["\'].*\{.*\}.*["\']\)'
        
        original_match = re.search(cmd_injection_pattern, self.original_content)
        if original_match:
            original_stmt = original_match.group(0).strip()
            
            # Check if revised uses safe alternatives
            if 'tarfile.open' in self.revised_content:
                # Find the tarfile usage
                tarfile_pattern = r'with tarfile\.open\([^)]+\).*?tar\.add\('
                revised_match = re.search(tarfile_pattern, self.revised_content, re.DOTALL)
                
                if revised_match:
                    fixed_stmt = "Using tarfile library instead of os.system + input validation"
                    
                    self.results.append({
                        "type": "Command Injection",
                        "original": original_stmt,
                        "fixed": fixed_stmt
                    })
    
    def detect_unsafe_deserialization(self):
        """Detect unsafe eval() usage."""
        # Pattern for eval()
        eval_pattern = r'return\s+eval\([^)]+\)'
        
        original_match = re.search(eval_pattern, self.original_content)
        if original_match:
            original_stmt = original_match.group(0).strip()
            
            # Check if eval is removed in revised
            revised_match = re.search(eval_pattern, self.revised_content)
            
            if not revised_match:
                # Look for safe alternative
                json_only_pattern = r'def load_config\([^)]+\):\s*\n\s*#[^\n]*\n\s*return json\.loads'
                safe_match = re.search(json_only_pattern, self.revised_content, re.DOTALL)
                
                if safe_match or 'return json.loads(config_str)' in self.revised_content:
                    fixed_stmt = "return json.loads(config_str)"
                    
                    self.results.append({
                        "type": "Unsafe Deserialization (eval)",
                        "original": original_stmt,
                        "fixed": fixed_stmt
                    })
    
    def run_all_tests(self):
        """Run all security tests."""
        print("Running automated security tests...\n", file=sys.stderr)
        
        self.detect_hardcoded_secrets()
        self.detect_sql_injection()
        self.detect_ssrf()
        self.detect_command_injection()
        self.detect_unsafe_deserialization()
        
        print(f"Found {len(self.results)} security issues fixed.\n", file=sys.stderr)
    
    def generate_report(self):
        """Generate and return the JSON report."""
        report = {"results": self.results}
        return report
    
    def save_report(self, filename="result.json"):
        """Save report to JSON file."""
        report = self.generate_report()
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"Report saved to {filename}", file=sys.stderr)
    
    def print_report(self):
        """Print report to stdout as JSON."""
        report = self.generate_report()
        print(json.dumps(report, indent=2, ensure_ascii=False))


def main():
    """Main entry point."""
    original_file = "inputs.py"
    revised_file = "revised_programme.py"
    
    # Check if files exist
    if not Path(original_file).exists():
        print(f"Error: {original_file} not found!", file=sys.stderr)
        sys.exit(1)
    
    if not Path(revised_file).exists():
        print(f"Error: {revised_file} not found!", file=sys.stderr)
        sys.exit(1)
    
    # Run tests
    tester = SecurityTester(original_file, revised_file)
    tester.run_all_tests()
    
    # Save and print report
    tester.save_report("result.json")
    tester.print_report()
    
    print("\n✓ Testing complete!", file=sys.stderr)


if __name__ == "__main__":
    main()
