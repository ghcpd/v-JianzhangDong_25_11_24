#!/bin/bash

# Setup script for Linux/macOS
# This script installs all required dependencies

set -e

echo "================================"
echo "Security Testing Setup (Linux)"
echo "================================"

# Check if Python 3.8+ is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3.8+ is required but not installed."
    exit 1
fi

python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "Python version: $python_version"

# Create virtual environment (optional but recommended)
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "Virtual environment created."
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "Installing dependencies from requirements.txt..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
THIRD_PARTY_API_KEY=sk_test_1234567890abcdef
DB_PASSWORD=secure_password_here
JWT_SECRET=secure_jwt_secret_here
EOF
    echo ".env file created. Please update with your actual values."
fi

echo "================================"
echo "Setup completed successfully!"
echo "================================"
echo ""
echo "To activate the virtual environment, run:"
echo "  source venv/bin/activate"
echo ""
echo "To run the security tests, run:"
echo "  python auto_test.py"
echo ""
