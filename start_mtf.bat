@echo off
REM ============================================================
REM MTF Scanner v5.0 - Windows Start Script
REM ============================================================

title MTF Scanner v5.0
cd /d "%~dp0"

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║              MTF SCANNER v5.0                            ║
echo  ║     Multi-Timeframe Crypto Analysis Platform             ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Please run install.bat first.
    pause
    exit /b 1
)

REM Check if server file exists
if not exist "scanner_server_v5.py" (
    echo [ERROR] scanner_server_v5.py not found!
    echo         Make sure all files are extracted properly.
    pause
    exit /b 1
)

echo Starting MTF Scanner server...
echo.
echo  ┌────────────────────────────────────────────────────────┐
echo  │  Server URL:  http://localhost:5000                    │
echo  │  Press Ctrl+C to stop the server                       │
echo  └────────────────────────────────────────────────────────┘
echo.

REM Wait a moment then open browser
start "" timeout /t 2 /nobreak >nul && start http://localhost:5000

REM Start the server
python scanner_server_v5.py

REM If server exits, pause to show any errors
echo.
echo Server stopped. Press any key to close...
pause >nul
