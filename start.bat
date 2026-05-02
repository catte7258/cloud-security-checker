@echo off
chcp 65001 >nul
title CloudSecurityChecker v1.0

echo ========================================
echo   Cloud Security Checker v1.0.0
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

REM Check Node
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js not found. Please install Node.js 18+
    pause
    exit /b 1
)

REM Start Django backend
echo [1/2] Starting Django backend (port 8000)...
start "CloudChecker-Backend" /MIN cmd /c "cd /d %~dp0backend && python manage.py runserver 0.0.0.0:8000"

REM Wait for backend
echo Waiting for backend to start...
timeout /t 3 /nobreak >nul

REM Start Vite frontend
echo [2/2] Starting Vite frontend (port 3000)...
start "CloudChecker-Frontend" /MIN cmd /c "cd /d %~dp0frontend && npx vite --host"

timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo   Startup complete!
echo   Frontend: http://localhost:3000
echo   Backend:  http://localhost:8000
echo ========================================
echo.
echo Run stop.bat to shutdown
echo.
pause
