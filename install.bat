@echo off
REM ============================================================
REM MTF Scanner v5.0 - Windows Installation Script
REM ============================================================
setlocal enabledelayedexpansion

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║          MTF SCANNER v5.0 - INSTALLATION                 ║
echo  ║     Multi-Timeframe Crypto Analysis Platform             ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.

REM Check for Python
echo [1/6] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Please install Python 3.8+ from python.org
    echo         Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYVER=%%i
echo       Found Python %PYVER%

REM Check Python version is 3.8+
python -c "import sys; exit(0 if sys.version_info >= (3,8) else 1)" 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.8 or higher required. You have %PYVER%
    pause
    exit /b 1
)

REM Upgrade pip
echo.
echo [2/6] Upgrading pip...
python -m pip install --upgrade pip --quiet

REM Install dependencies
echo.
echo [3/6] Installing dependencies (this may take a few minutes)...
python -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [WARNING] Some packages may have failed. Trying individually...
    python -m pip install flask flask-cors ccxt pandas numpy requests --quiet
)

REM Install optional packages
echo.
echo [4/6] Installing optional packages...
python -m pip install ta vaderSentiment feedparser termcolor colorama --quiet 2>nul

REM Try to install pywin32 for shortcuts (optional)
python -m pip install pywin32 --quiet 2>nul

REM Create desktop shortcut
echo.
echo [5/6] Creating desktop shortcut...
set DESKTOP=%USERPROFILE%\Desktop
set SCRIPT_DIR=%~dp0

REM Create VBS script to make shortcut
echo Set oWS = WScript.CreateObject("WScript.Shell") > "%TEMP%\CreateShortcut.vbs"
echo sLinkFile = "%DESKTOP%\MTF Scanner.lnk" >> "%TEMP%\CreateShortcut.vbs"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%TEMP%\CreateShortcut.vbs"
echo oLink.TargetPath = "%SCRIPT_DIR%start_mtf.bat" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.WorkingDirectory = "%SCRIPT_DIR%" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.Description = "MTF Scanner v5.0 - Crypto Analysis" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.IconLocation = "%SCRIPT_DIR%mtf_scanner.ico" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.Save >> "%TEMP%\CreateShortcut.vbs"
cscript //nologo "%TEMP%\CreateShortcut.vbs"
del "%TEMP%\CreateShortcut.vbs"

if exist "%DESKTOP%\MTF Scanner.lnk" (
    echo       Desktop shortcut created successfully!
) else (
    echo       [NOTE] Could not create shortcut. You can run start_mtf.bat manually.
)

REM Verify installation
echo.
echo [6/6] Verifying installation...
python -c "import flask, ccxt, pandas, numpy, requests; print('       All core packages installed successfully!')"
if errorlevel 1 (
    echo [WARNING] Some packages may not be installed correctly.
    echo          Try running: pip install -r requirements.txt
)

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║              INSTALLATION COMPLETE!                      ║
echo  ╠══════════════════════════════════════════════════════════╣
echo  ║                                                          ║
echo  ║  To start MTF Scanner:                                   ║
echo  ║    1. Double-click "MTF Scanner" on your Desktop         ║
echo  ║       OR                                                 ║
echo  ║    2. Run start_mtf.bat in this folder                   ║
echo  ║                                                          ║
echo  ║  The scanner will open in your browser at:               ║
echo  ║    http://localhost:5000                                 ║
echo  ║                                                          ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.

pause
