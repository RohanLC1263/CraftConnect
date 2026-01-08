@echo off
REM CraftConnect - Mission Backend Startup Script
REM This script starts ONLY the FastAPI mission backend (app/main.py).

echo ========================================
echo CraftConnect - Starting Mission Backend
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

echo [1/2] Installing backend dependencies (requirements.txt)...
pip install -r requirements.txt

echo.
echo [2/2] Starting FastAPI Mission Backend (Port 8000)...
echo ========================================
echo Application URLs:
echo   Backend:  http://localhost:8000
echo   API Docs: http://localhost:8000/docs
echo ========================================
echo.
echo Press Ctrl+C to stop the server
echo.

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
