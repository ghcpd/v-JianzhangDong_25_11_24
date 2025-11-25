@echo off
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate
pip install -r requirements.txt
python auto_test.py --original inputs.py --revised revised_programme.py

type result.json

echo Done.
