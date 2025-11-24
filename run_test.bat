@echo off
setlocal

if exist .venv (
    call .venv\Scripts\activate.bat
)

python auto_test.py

endlocal