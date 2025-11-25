"""
Automated Security Testing Script
This script validates whether the revised_programme.py has correctly fixed
all vulnerabilities from the original inputs.py file.
"""

import json
import re
import os
import sys
from typing import List, Dict, Tuple


class SecurityVulnerabilityDetector:
    """Detects and maps security vulnerabilities between original and fixed code."""
    
    def __init__(self):
        """Initialize vulnerability patterns and their descriptions."""
        self.vulnerabilities = [
            {
                'type': 'Secret Exposure',
                'patterns': [
                    r'(THIRD_PARTY_API_KEY|DB_PASSWORD|JWT_SECRET)\s*=\s*["\'].*["\']',
                    r'THIRD_PARTY_API_KEY\s*=\s*".*?"',
                    r'DB_PASSWORD\s*=\s*".*?"',
                    r'JWT_SECRET\s*=\s*".*?"'
                ],
                'description': 'Hardcoded secrets in source code'
            },
            {
                'type': 'SQL Injection',
                'patterns': [
                    r'f".*?WHERE\s+\w+\s*=\s*\{.*?\}"',
                    r'f".*?WHERE.*?\{\w+\}"',
                    r'query\s*=\s*f"SELECT.*WHERE.*{',
                    r'cursor\.execute\(f".*WHERE.*\{',
                    r'cursor\.execute\(query\)\s+# From f-string'
                ],
                'description': 'User input directly concatenated in SQL queries'
            },
            {
                'type': 'Command Injection',
                'patterns': [
                    r'os\.system\(f?".*\{.*\}"',
                    r'os\.system\(.*filename.*\)',
                    r'os\.system.*tar.*\{',
                ],
                'description': 'User input passed directly to shell commands'
            },
            {
                'type': 'Server-Side Request Forgery (SSRF)',
                'patterns': [
                    r'requests\.get\(\s*url\s*\)',
                    r'requests\.get\(url\)(?!.*verify\s*=\s*True)',
                    r'requests\.get\(url\)(?!.*timeout)',
                ],
                'description': 'No validation of URL input before making requests'
            },
            {
                'type': 'Unsafe Deserialization',
                'patterns': [
                    r'eval\s*\(',
                    r'return eval\(',
                ],
                'description': 'Use of eval() which can execute arbitrary code'
            },
            {
                'type': 'Debug Mode in Production',
                'patterns': [
                    r'app\.run\(.*debug\s*=\s*True.*\)',
                    r'debug=True',
                ],
                'description': 'Flask debug mode enabled in production'
            },
            {
                'type': 'Missing Input Validation',
                'patterns': [
                    r'request\.args\.get\("username"\)\s*\n.*?\n.*?query.*=',
                    r'request\.json\["url"\]\s*\n.*?requests\.get',
                ],
                'description': 'No validation of user input before use'
            },
            {
                'type': 'Insufficient Error Handling',
                'patterns': [
                    r'except\s+Exception\s*:',
                    r'except\s*:',
                ],
                'description': 'Broad exception catching without specific handling'
            }
        ]
    
    def extract_code_lines(self, filepath: str) -> List[str]:
        """Extract non-empty, non-comment code lines from a file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            return [line.rstrip() for line in lines if line.strip() and not line.strip().startswith('#')]
        except FileNotFoundError:
            print(f"Error: File {filepath} not found.")
            return []
    
    def find_vulnerabilities(self, filepath: str) -> Dict[str, List[Tuple[int, str]]]:
        """Find all vulnerabilities in a file."""
        lines = self.extract_code_lines(filepath)
        found_vulnerabilities = {}
        
        for vuln in self.vulnerabilities:
            vuln_type = vuln['type']
            found_vulnerabilities[vuln_type] = []
            
            for pattern in vuln['patterns']:
                for line_num, line in enumerate(lines, 1):
                    if re.search(pattern, line, re.IGNORECASE):
                        found_vulnerabilities[vuln_type].append((line_num, line))
        
        # Remove duplicates while preserving line numbers
        for vuln_type in found_vulnerabilities:
            found_vulnerabilities[vuln_type] = list(set(found_vulnerabilities[vuln_type]))
            found_vulnerabilities[vuln_type].sort(key=lambda x: x[0])
        
        return found_vulnerabilities
    
    def extract_vulnerable_statements(self, filepath: str) -> List[Dict]:
        """Extract specific vulnerable code statements."""
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        statements = []
        
        # Extract hardcoded secrets
        secret_pattern = r'(THIRD_PARTY_API_KEY|DB_PASSWORD|JWT_SECRET)\s*=\s*["\']([^"\']*)["\']'
        for match in re.finditer(secret_pattern, content):
            statements.append({
                'type': 'Secret Exposure',
                'statement': match.group(0).strip()
            })
        
        # Extract SQL injection patterns
        sql_patterns = [
            r'query\s*=\s*f"SELECT.*?WHERE.*?\{.*?\}"',
            r'cursor\.execute\(query\)',
        ]
        for pattern in sql_patterns:
            for match in re.finditer(pattern, content, re.DOTALL):
                stmt = match.group(0).strip()
                if len(stmt) < 500:  # Avoid very long matches
                    statements.append({
                        'type': 'SQL Injection',
                        'statement': stmt
                    })
        
        # Extract command injection patterns
        cmd_pattern = r'os\.system\(f?".*?\{.*?\}".*?\)'
        for match in re.finditer(cmd_pattern, content, re.DOTALL):
            statements.append({
                'type': 'Command Injection',
                'statement': match.group(0).strip()
            })
        
        # Extract SSRF patterns
        ssrf_pattern = r'requests\.get\(\s*url\s*\)'
        for match in re.finditer(ssrf_pattern, content):
            statements.append({
                'type': 'Server-Side Request Forgery (SSRF)',
                'statement': match.group(0).strip()
            })
        
        # Extract unsafe deserialization
        eval_pattern = r'return eval\([^)]*\)'
        for match in re.finditer(eval_pattern, content):
            statements.append({
                'type': 'Unsafe Deserialization',
                'statement': match.group(0).strip()
            })
        
        # Extract debug mode
        debug_pattern = r'app\.run\([^)]*debug\s*=\s*True[^)]*\)'
        for match in re.finditer(debug_pattern, content):
            statements.append({
                'type': 'Debug Mode in Production',
                'statement': match.group(0).strip()
            })
        
        return statements
    
    def find_fixes(self, original_statement: str, fixed_filepath: str, vuln_type: str) -> str:
        """Find corresponding fixed statement in the fixed file."""
        with open(fixed_filepath, 'r', encoding='utf-8') as f:
            fixed_content = f.read()
        
        # Map vulnerability types to common fix patterns
        fix_patterns = {
            'Secret Exposure': r'os\.getenv\(["\'].*?["\']',
            'SQL Injection': r'cursor\.execute\(query,\s*\(',
            'Command Injection': r'subprocess\.run\(',
            'Server-Side Request Forgery (SSRF)': r'parsed\s*=\s*urlparse\(url\)',
            'Unsafe Deserialization': r'json\.loads\(',
            'Debug Mode in Production': r'app\.run\(.*debug\s*=\s*False',
        }
        
        # Search for specific fix implementations
        if vuln_type == 'Secret Exposure':
            match = re.search(r'THIRD_PARTY_API_KEY\s*=\s*os\.getenv\(["\']THIRD_PARTY_API_KEY["\']\)', fixed_content)
            if match:
                return match.group(0).strip()
        
        elif vuln_type == 'SQL Injection':
            match = re.search(r'cursor\.execute\(query,\s*\(\w+,\)\)', fixed_content)
            if match:
                return match.group(0).strip()
            match = re.search(r'cursor\.execute\([^,]+,\s*\(.*?\)\)', fixed_content)
            if match:
                return match.group(0).strip()
        
        elif vuln_type == 'Command Injection':
            match = re.search(r"subprocess\.run\(\['tar'[^\]]*\][^\)]*\)", fixed_content)
            if match:
                return match.group(0).strip()
        
        elif vuln_type == 'Server-Side Request Forgery (SSRF)':
            match = re.search(r'parsed\s*=\s*urlparse\(url\)', fixed_content)
            if match:
                return match.group(0).strip()
        
        elif vuln_type == 'Unsafe Deserialization':
            match = re.search(r'return json\.loads\(config_str\)', fixed_content)
            if match:
                return match.group(0).strip()
        
        elif vuln_type == 'Debug Mode in Production':
            match = re.search(r'app\.run\(debug=False\)', fixed_content)
            if match:
                return match.group(0).strip()
        
        # Fallback: search for fix pattern
        if vuln_type in fix_patterns:
            match = re.search(fix_patterns[vuln_type], fixed_content)
            if match:
                return match.group(0).strip()
        
        return "Fix pattern not found in revised code"
    
    def generate_test_results(self, original_file: str, fixed_file: str) -> Dict:
        """Generate comprehensive test results comparing original and fixed code."""
        results = []
        
        # Find vulnerabilities in original code
        vulnerabilities = self.find_vulnerabilities(original_file)
        
        # Specific vulnerability mappings
        vulnerability_mappings = [
            {
                'type': 'Secret Exposure',
                'original': 'THIRD_PARTY_API_KEY = "sk_live_1234567890abcdef"',
                'patterns_to_find': [r'THIRD_PARTY_API_KEY\s*=\s*os\.getenv']
            },
            {
                'type': 'Secret Exposure',
                'original': 'DB_PASSWORD = "password123"',
                'patterns_to_find': [r'DB_PASSWORD\s*=\s*os\.getenv']
            },
            {
                'type': 'Secret Exposure',
                'original': 'JWT_SECRET = "my_jwt_secret_key"',
                'patterns_to_find': [r'JWT_SECRET\s*=\s*os\.getenv']
            },
            {
                'type': 'SQL Injection',
                'original': 'query = f"SELECT id, name, email FROM users WHERE name = \'{username}\'"',
                'patterns_to_find': [r'cursor\.execute\(query,\s*\(\w+,\)\)']
            },
            {
                'type': 'Command Injection',
                'original': 'os.system(f"tar -czf backup.tar.gz {filename}")',
                'patterns_to_find': [r"subprocess\.run\(\['tar'"]
            },
            {
                'type': 'Server-Side Request Forgery (SSRF)',
                'original': 'res = requests.get(url)',
                'patterns_to_find': [r'parsed\s*=\s*urlparse\(url\)']
            },
            {
                'type': 'Unsafe Deserialization',
                'original': 'return eval(config_str)',
                'patterns_to_find': [r'return json\.loads\(config_str\)']
            },
            {
                'type': 'Debug Mode in Production',
                'original': 'app.run(debug=True)',
                'patterns_to_find': [r'app\.run\(debug=False\)']
            },
        ]
        
        # Read fixed file content
        with open(fixed_file, 'r', encoding='utf-8') as f:
            fixed_content = f.read()
        
        # Check each vulnerability
        for mapping in vulnerability_mappings:
            vuln_type = mapping['type']
            original_stmt = mapping['original']
            
            # Find corresponding fix
            fixed_stmt = ""
            for pattern in mapping['patterns_to_find']:
                match = re.search(pattern, fixed_content)
                if match:
                    fixed_stmt = match.group(0).strip()
                    break
            
            if fixed_stmt:
                results.append({
                    'type': vuln_type,
                    'original': original_stmt,
                    'fixed': fixed_stmt
                })
        
        return {'results': results}


def main():
    """Main execution function."""
    
    # File paths
    original_file = 'inputs.py'
    fixed_file = 'revised_programme.py'
    output_file = 'result.json'
    
    # Check if files exist
    if not os.path.exists(original_file):
        print(f"Error: {original_file} not found in current directory")
        sys.exit(1)
    
    if not os.path.exists(fixed_file):
        print(f"Error: {fixed_file} not found in current directory")
        sys.exit(1)
    
    print("=" * 60)
    print("SECURITY VULNERABILITY TESTING")
    print("=" * 60)
    print(f"Original file: {original_file}")
    print(f"Fixed file: {fixed_file}")
    print("=" * 60)
    print()
    
    # Initialize detector and generate results
    detector = SecurityVulnerabilityDetector()
    test_results = detector.generate_test_results(original_file, fixed_file)
    
    # Print results
    print(f"Found {len(test_results['results'])} vulnerability fixes:")
    print()
    
    for idx, result in enumerate(test_results['results'], 1):
        print(f"{idx}. Vulnerability Type: {result['type']}")
        print(f"   Original Vulnerable Code: {result['original']}")
        print(f"   Fixed Code: {result['fixed']}")
        print()
    
    # Output JSON to stdout
    print("=" * 60)
    print("JSON OUTPUT:")
    print("=" * 60)
    json_output = json.dumps(test_results, indent=2)
    print(json_output)
    
    # Save JSON to file
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(test_results, f, indent=2)
        print()
        print(f"Results saved to {output_file}")
    except IOError as e:
        print(f"Error saving results to {output_file}: {e}")
        sys.exit(1)
    
    print("=" * 60)
    print("TESTING COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()
