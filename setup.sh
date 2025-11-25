#!/usr/bin/env bash
set -euo pipefail

echo "Installing python dependencies..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo "Done. You can run the tests with: python auto_test.py"
