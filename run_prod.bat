@echo off
echo ==========================================
echo   CraftConnect Production Build
echo ==========================================

echo [1/4] Building Frontend...
cd craftconnect-frontend
call npm run build
if %errorlevel% neq 0 (
    echo Frontend build failed!
    exit /b %errorlevel%
)
cd ..

echo [2/4] Preparing Static Assets...
if not exist "app\frontend_dist" mkdir "app\frontend_dist"
echo Copying dist to app/frontend_dist...
xcopy /E /I /Y "craftconnect-frontend\dist" "app\frontend_dist"

echo [3/4] Starting FastAPI Server (Production Mode)...
echo Serving on http://localhost:8000
echo Ctrl+C to stop.

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
