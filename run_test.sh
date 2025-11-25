#!/usr/bin/env bash
set -e

# Optional: create virtual env
if [ ! -d "venv" ]; then
  python3 -m venv venv
fi
. venv/bin/activate
pip install -r requirements.txt

python auto_test.py --original inputs.py --revised revised_programme.py

# show result
cat result.json

echo "Done."