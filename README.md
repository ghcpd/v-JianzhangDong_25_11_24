# Security Fix Test Suite

This repository includes:
- `inputs.py`: original insecure program
- `revised_programme.py`: secure rewrite
- `auto_test.py`: script to detect vulnerabilities in `inputs.py` and verify that `revised_programme.py` addressed them
- `requirements.txt`: dependencies
- `Dockerfile`: builds a container that runs the revised program
- `setup.sh` and `setup.bat`: set up a Python virtual environment and install dependencies
- `run_test.sh` and `run_test.bat`: run `auto_test.py` and save `result.json`

## Quick start (Linux)

```bash
./setup.sh
source venv/bin/activate
./run_test.sh
```

## Quick start (Windows)

```bat
setup.bat
venv\Scripts\activate
run_test.bat
```

## Docker

To build the container run:

```bash
docker build -t secure-app:latest .
```

To run:

```bash
docker run -e THIRD_PARTY_API_KEY=abc -e JWT_SECRET=abc -p 5000:5000 secure-app:latest
```

## What `auto_test.py` checks
It finds and reports these vulnerability types from the original program and attempts to find corresponding fixes in the revised program:
- Hard-coded secrets
- SQL injection
- SSRF (unvalidated external requests)
- Command injection
- Unsafe deserialization

It prints a JSON object to stdout and writes the same content to `result.json`.

