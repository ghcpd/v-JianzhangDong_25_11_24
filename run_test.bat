@echo off
REM One-Click Test Execution Script for Windows
REM This script sets up the environment and runs the security tests

setlocal enabledelayedexpansion

echo ================================
echo Security Testing - One-Click Run
echo ================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is required but not installed.
    echo Please install Python 3.8+ from https://www.python.org/
    exit /b 1
)

REM Check if virtual environment exists, if not create it
if not exist "venv" (
    echo Virtual environment not found. Creating...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/upgrade dependencies
echo Installing dependencies...
python -m pip install -q --upgrade pip
pip install -q -r requirements.txt

REM Create .env if it doesn't exist
if not exist ".env" (
    echo Creating .env file...
    (
        echo THIRD_PARTY_API_KEY=sk_test_1234567890abcdef
        echo DB_PASSWORD=secure_password_here
        echo JWT_SECRET=secure_jwt_secret_here
    ) > .env
)

REM Run the security tests
echo.
echo ================================
echo Running Security Tests
echo ================================
echo.

python auto_test.py

REM Check exit status
if errorlevel 1 (
    echo.
    echo ================================
    echo Testing failed!
    echo ================================
    exit /b 1
) else (
    echo.
    echo ================================
    echo Testing completed successfully!
    echo ================================
)

endlocal
