@echo off
REM Setup script for Windows
REM This script installs all required dependencies

setlocal enabledelayedexpansion

echo ================================
echo Security Testing Setup (Windows)
echo ================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is required but not installed.
    echo Please install Python 3.8+ from https://www.python.org/
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do set PYTHON_VERSION=%%i
echo %PYTHON_VERSION%

REM Create virtual environment (optional but recommended)
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    echo Virtual environment created.
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install requirements
echo Installing dependencies from requirements.txt...
pip install -r requirements.txt

REM Create .env file if it doesn't exist
if not exist ".env" (
    echo Creating .env file...
    (
        echo THIRD_PARTY_API_KEY=sk_test_1234567890abcdef
        echo DB_PASSWORD=secure_password_here
        echo JWT_SECRET=secure_jwt_secret_here
    ) > .env
    echo .env file created. Please update with your actual values.
)

echo.
echo ================================
echo Setup completed successfully!
echo ================================
echo.
echo To activate the virtual environment, run:
echo   venv\Scripts\activate.bat
echo.
echo To run the security tests, run:
echo   python auto_test.py
echo.

endlocal
