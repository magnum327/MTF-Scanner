@echo off
REM ============================================================================
REM MTF Scanner v5.0 - Windows Startup Script
REM Starts server and opens browser automatically
REM ============================================================================

title MTF Scanner

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.9+ from https://www.python.org/
    pause
    exit /b 1
)

REM Check if server is already running
netstat -ano | findstr ":5000" >nul 2>&1
if not errorlevel 1 (
    echo [INFO] MTF Scanner is already running.
    echo Opening browser...
    start http://localhost:5000
    exit /b 0
)

echo Starting MTF Scanner...

REM Start server in background (minimized window)
start /min "MTF Scanner Server" python scanner_server_v5.py

REM Wait for server to start
echo Waiting for server...
timeout /t 2 /nobreak >nul

REM Try to connect (retry a few times)
set RETRIES=5
:retry
netstat -ano | findstr ":5000" >nul 2>&1
if errorlevel 1 (
    set /a RETRIES=%RETRIES%-1
    if %RETRIES% gtr 0 (
        timeout /t 1 /nobreak >nul
        goto :retry
    )
    echo [ERROR] Server failed to start
    pause
    exit /b 1
)

REM Open browser
start http://localhost:5000
