#!/bin/bash

# One-Click Test Execution Script for Linux/macOS
# This script sets up the environment and runs the security tests

set -e

echo "================================"
echo "Security Testing - One-Click Run"
echo "================================"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python3 is required but not installed."
    exit 1
fi

# Check if virtual environment exists, if not create it
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Creating..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/upgrade dependencies
echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
THIRD_PARTY_API_KEY=sk_test_1234567890abcdef
DB_PASSWORD=secure_password_here
JWT_SECRET=secure_jwt_secret_here
EOF
fi

# Run the security tests
echo ""
echo "================================"
echo "Running Security Tests"
echo "================================"
echo ""

python auto_test.py

# Exit status
if [ $? -eq 0 ]; then
    echo ""
    echo "================================"
    echo "Testing completed successfully!"
    echo "================================"
else
    echo ""
    echo "================================"
    echo "Testing failed!"
    echo "================================"
    exit 1
fi
