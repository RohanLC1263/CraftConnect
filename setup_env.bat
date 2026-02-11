@echo off
REM CraftConnect - Environment Setup Script
REM This script installs necessary dependencies.

echo ========================================
echo CraftConnect - Setting up Environment
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

echo [1/1] Installing backend dependencies (requirements.txt)...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ERROR: Installation failed. Please check the logs.
    pause
    exit /b 1
)

echo.
echo Setup complete. You can now run 'run_app.bat'.
pause
