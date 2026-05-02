@echo off
chcp 65001 >nul
title CloudSecurityChecker - Shutdown

echo Shutting down Cloud Security Checker...

REM Kill Django (port 8000)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    taskkill /F /PID %%a >nul 2>&1
    echo [OK] Django backend stopped (PID: %%a)
)

REM Kill Vite/Node (port 3000)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :3000 ^| findstr LISTENING') do (
    taskkill /F /PID %%a >nul 2>&1
    echo [OK] Vite frontend stopped (PID: %%a)
)

REM Kill any remaining python/node processes for this project
taskkill /F /FI "WINDOWTITLE eq CloudChecker*" >nul 2>&1

echo.
echo All processes stopped.
pause
