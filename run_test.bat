@echo off

echo ==========================================
echo   Automated Security Test Runner
echo ==========================================

REM Check if virtual environment exists
if not exist "venv" (
    echo Virtual environment not found. Running setup...
    call setup.bat
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if required files exist
if not exist "inputs.py" (
    echo Error: inputs.py not found!
    exit /b 1
)

if not exist "revised_programme.py" (
    echo Error: revised_programme.py not found!
    exit /b 1
)

if not exist "auto_test.py" (
    echo Error: auto_test.py not found!
    exit /b 1
)

REM Run the automated test
echo.
echo Running automated security tests...
echo ==========================================
python auto_test.py

REM Check exit code
if %errorlevel% equ 0 (
    echo.
    echo ==========================================
    echo √ Tests completed successfully!
    echo Results saved to result.json
    echo ==========================================
) else (
    echo.
    echo ==========================================
    echo × Tests failed!
    echo ==========================================
    exit /b 1
)
