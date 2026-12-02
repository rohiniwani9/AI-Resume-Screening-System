@echo off
echo ====================================
echo   Resume Screening System
echo ====================================
echo.

echo [1/2] Starting Backend...
cd /d "%~dp0\backend"
start "Backend" cmd /k "python -m pip install -r requirements.txt && python -m uvicorn main:app --host 0.0.0.0 --port 8000"

echo Waiting for backend to start...
timeout /t 4 /nobreak >nul

echo [2/2] Starting Frontend...
cd /d "%~dp0\frontend"
start "Frontend" cmd /k "python -m http.server 5500"

echo Waiting for frontend to start...
timeout /t 2 /nobreak >nul

echo.
echo ====================================
echo   App is running!
echo   Open: http://localhost:5500
echo ====================================
echo.
start http://localhost:5500/index.html
