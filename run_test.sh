#!/bin/bash

echo "==========================================
  Automated Security Test Runner
=========================================="

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Running setup..."
    ./setup.sh
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Check if required files exist
if [ ! -f "inputs.py" ]; then
    echo "Error: inputs.py not found!"
    exit 1
fi

if [ ! -f "revised_programme.py" ]; then
    echo "Error: revised_programme.py not found!"
    exit 1
fi

if [ ! -f "auto_test.py" ]; then
    echo "Error: auto_test.py not found!"
    exit 1
fi

# Run the automated test
echo ""
echo "Running automated security tests..."
echo "=========================================="
python3 auto_test.py

# Check exit code
if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✓ Tests completed successfully!"
    echo "Results saved to result.json"
    echo "=========================================="
else
    echo ""
    echo "=========================================="
    echo "✗ Tests failed!"
    echo "=========================================="
    exit 1
fi
