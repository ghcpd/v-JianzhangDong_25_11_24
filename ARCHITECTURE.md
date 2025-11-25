# Package Architecture

## 📐 System Overview

```
┌─────────────────────────────────────────────────────────────┐
│            Automated Security Testing Package               │
└─────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────┐
│                        INPUT FILES                                │
├───────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐              ┌──────────────────┐         │
│  │   inputs.py      │              │ revised_programme│         │
│  │  (Original)      │              │     .py          │         │
│  │                  │              │   (Fixed)        │         │
│  │ • Hard-coded     │              │ • Environment    │         │
│  │   secrets        │              │   variables      │         │
│  │ • SQL injection  │     VS       │ • Parameterized  │         │
│  │ • SSRF           │              │   queries        │         │
│  │ • Command inj.   │              │ • URL validation │         │
│  │ • Unsafe eval()  │              │ • Safe file ops  │         │
│  └──────────────────┘              └──────────────────┘         │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌───────────────────────────────────────────────────────────────────┐
│                     TESTING ENGINE                                │
├───────────────────────────────────────────────────────────────────┤
│                                                                   │
│                      auto_test.py                                 │
│                   SecurityTester Class                            │
│                                                                   │
│  ┌────────────────────────────────────────────────────────┐     │
│  │  Detection Methods:                                    │     │
│  │  ├─ detect_hardcoded_secrets()                         │     │
│  │  ├─ detect_sql_injection()                             │     │
│  │  ├─ detect_ssrf()                                      │     │
│  │  ├─ detect_command_injection()                         │     │
│  │  └─ detect_unsafe_deserialization()                    │     │
│  │                                                         │     │
│  │  Analysis Process:                                     │     │
│  │  1. Read both files                                    │     │
│  │  2. Pattern matching & regex analysis                  │     │
│  │  3. Compare original vs. fixed                         │     │
│  │  4. Generate results                                   │     │
│  └────────────────────────────────────────────────────────┘     │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌───────────────────────────────────────────────────────────────────┐
│                        OUTPUT                                     │
├───────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌─────────────────┐                    ┌─────────────────┐     │
│  │  Console Output │                    │  result.json    │     │
│  │  (stdout)       │                    │  (file)         │     │
│  │                 │                    │                 │     │
│  │  {              │    ══════════>     │  {              │     │
│  │   "results": [  │                    │   "results": [  │     │
│  │     {...}       │                    │     {...}       │     │
│  │   ]             │                    │   ]             │     │
│  │  }              │                    │  }              │     │
│  └─────────────────┘                    └─────────────────┘     │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘


## 🔄 Execution Flow

┌─────────────────┐
│  User Executes  │
│  run_test.bat   │
│       or        │
│  run_test.sh    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Check/Setup    │
│  Virtual Env    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Verify Files   │
│  Exist          │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Run            │
│  auto_test.py   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Read Source    │
│  Files          │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Run Detection  │
│  Methods        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Generate JSON  │
│  Results        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Print to       │
│  stdout         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Save to        │
│  result.json    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Report Success │
└─────────────────┘


## 🏗️ Project Structure

```
v-JianzhangDong_25_11_24/
│
├── 📄 Core Python Files
│   ├── inputs.py              # Original vulnerable code
│   ├── revised_programme.py   # Security-fixed code
│   └── auto_test.py           # Automated test validator
│
├── 🔧 Environment Setup
│   ├── requirements.txt       # Python dependencies
│   ├── Dockerfile             # Container definition
│   ├── setup.sh              # Linux/macOS setup
│   └── setup.bat             # Windows setup
│
├── ▶️ Execution Scripts
│   ├── run_test.sh           # Linux/macOS runner
│   └── run_test.bat          # Windows runner
│
├── 📊 Output
│   └── result.json           # Generated test results
│
└── 📚 Documentation
    ├── README.md             # Complete guide
    ├── SUMMARY.md            # Project summary
    ├── QUICK_REFERENCE.md    # Quick start guide
    └── ARCHITECTURE.md       # This file
```

## 🎯 Component Interactions

```
┌──────────────┐     reads      ┌──────────────┐
│  inputs.py   │ ◄────────────── │              │
└──────────────┘                 │              │
                                 │  auto_test   │
┌──────────────┐     reads      │     .py      │
│  revised_    │ ◄────────────── │              │
│  programme   │                 │              │
│     .py      │                 └──────┬───────┘
└──────────────┘                        │
                                        │ writes
                                        ▼
                                 ┌──────────────┐
                                 │ result.json  │
                                 └──────────────┘

┌──────────────┐    installs    ┌──────────────┐
│ requirements │ ◄────────────── │  setup.sh/   │
│    .txt      │                 │  setup.bat   │
└──────────────┘                 └──────────────┘

┌──────────────┐     runs       ┌──────────────┐
│ run_test.sh/ │ ──────────────► │ auto_test.py │
│ run_test.bat │                 └──────────────┘
└──────────────┘
```

## 🔍 Detection Logic Flow

```
For each vulnerability type:

1. SCAN ORIGINAL
   │
   ├─► Find pattern in inputs.py
   │
   └─► Extract vulnerable statement

2. VERIFY FIX
   │
   ├─► Search for fix pattern in revised_programme.py
   │
   └─► Extract fixed statement

3. RECORD RESULT
   │
   └─► Add to results array:
       {
         "type": "...",
         "original": "...",
         "fixed": "..."
       }
```

## 🐳 Docker Architecture

```
┌─────────────────────────────────────┐
│      Docker Container               │
│  ┌───────────────────────────────┐  │
│  │  Python 3.11-slim             │  │
│  └───────────────────────────────┘  │
│                                     │
│  ┌───────────────────────────────┐  │
│  │  Installed Dependencies       │  │
│  │  • flask                      │  │
│  │  • requests                   │  │
│  └───────────────────────────────┘  │
│                                     │
│  ┌───────────────────────────────┐  │
│  │  Application Files            │  │
│  │  • inputs.py                  │  │
│  │  • revised_programme.py       │  │
│  │  • auto_test.py               │  │
│  └───────────────────────────────┘  │
│                                     │
│  ┌───────────────────────────────┐  │
│  │  Environment Variables        │  │
│  │  (configurable)               │  │
│  └───────────────────────────────┘  │
│                                     │
│  CMD: python auto_test.py           │
└─────────────────────────────────────┘
```

## 🧩 Extensibility Points

To add new vulnerability detection:

```python
# In auto_test.py, SecurityTester class

def detect_new_vulnerability(self):
    """Detect new vulnerability type."""
    
    # 1. Define pattern for original code
    original_pattern = r'...'
    
    # 2. Search in original file
    match = re.search(original_pattern, self.original_content)
    
    if match:
        original_stmt = match.group(0).strip()
        
        # 3. Define pattern for fixed code
        fixed_pattern = r'...'
        
        # 4. Search in revised file
        fixed_match = re.search(fixed_pattern, self.revised_content)
        
        if fixed_match:
            fixed_stmt = fixed_match.group(0).strip()
            
            # 5. Add to results
            self.results.append({
                "type": "New Vulnerability Type",
                "original": original_stmt,
                "fixed": fixed_stmt
            })

# Then add to run_all_tests():
def run_all_tests(self):
    self.detect_hardcoded_secrets()
    # ... existing tests ...
    self.detect_new_vulnerability()  # Add here
```

## 📈 Scalability

The package can be extended to:
- ✅ Test multiple files simultaneously
- ✅ Support additional programming languages
- ✅ Generate HTML/PDF reports
- ✅ Integrate with CI/CD pipelines
- ✅ Add custom vulnerability patterns
- ✅ Severity scoring system
- ✅ Automatic fix suggestions

---

**Design Principles:**
- 🎯 Modularity: Each component has single responsibility
- 🔄 Reusability: Detection methods are independent
- 📦 Portability: Works on Windows, Linux, macOS, Docker
- 🧪 Testability: Each detection method can be tested independently
- 📚 Documentation: Clear, comprehensive guides
