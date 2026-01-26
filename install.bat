@echo off
REM ============================================================================
REM MTF Scanner v5.0 - Windows Installation Script
REM ============================================================================

title MTF Scanner Installer

echo.
echo  ███╗   ███╗████████╗███████╗    ███████╗ ██████╗ █████╗ ███╗   ██╗███╗   ██╗███████╗██████╗ 
echo  ████╗ ████║╚══██╔══╝██╔════╝    ██╔════╝██╔════╝██╔══██╗████╗  ██║████╗  ██║██╔════╝██╔══██╗
echo  ██╔████╔██║   ██║   █████╗      ███████╗██║     ███████║██╔██╗ ██║██╔██╗ ██║█████╗  ██████╔╝
echo  ██║╚██╔╝██║   ██║   ██╔══╝      ╚════██║██║     ██╔══██║██║╚██╗██║██║╚██╗██║██╔══╝  ██╔══██╗
echo  ██║ ╚═╝ ██║   ██║   ██║         ███████║╚██████╗██║  ██║██║ ╚████║██║ ╚████║███████╗██║  ██║
echo  ╚═╝     ╚═╝   ╚═╝   ╚═╝         ╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝
echo.
echo                              Installation Script v5.0
echo.
echo ============================================================================

cd /d "%~dp0"

echo [1/4] Checking Python installation...

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo.
    echo Please install Python 3.9+ from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYVER=%%i
echo [OK] Found Python %PYVER%

echo.
echo [2/4] Upgrading pip...
python -m pip install --upgrade pip --quiet

echo.
echo [3/4] Installing dependencies...
echo This may take a few minutes...
echo.

python -m pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo [WARNING] Some packages may have failed to install
    echo Trying alternative installation...
    python -m pip install flask flask-cors ccxt pandas numpy requests vaderSentiment scipy feedparser termcolor
)

echo.
echo [4/4] Creating desktop shortcut...

REM Create VBS script to make shortcut
set SCRIPT_DIR=%~dp0
set SHORTCUT_NAME=MTF Scanner
set DESKTOP=%USERPROFILE%\Desktop

REM Create the shortcut using PowerShell with custom icon
powershell -Command "$WshShell = New-Object -ComObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%DESKTOP%\%SHORTCUT_NAME%.lnk'); $Shortcut.TargetPath = '%SCRIPT_DIR%start_mtf.bat'; $Shortcut.WorkingDirectory = '%SCRIPT_DIR%'; $Shortcut.IconLocation = '%SCRIPT_DIR%mtf_scanner.ico'; $Shortcut.Description = 'MTF Scanner v5.0 - Multi-Timeframe Crypto Analysis'; $Shortcut.Save()"

if exist "%DESKTOP%\%SHORTCUT_NAME%.lnk" (
    echo [OK] Desktop shortcut created: %SHORTCUT_NAME%
) else (
    echo [WARNING] Could not create desktop shortcut
)

echo.
echo ============================================================================
echo [SUCCESS] Installation complete!
echo ============================================================================
echo.
echo Quick Start:
echo   Double-click "MTF Scanner" on your Desktop
echo   Or double-click start_mtf.bat in this folder
echo.
echo Manual Start:
echo   python scanner_server_v5.py
echo.
echo Access the scanner at:
echo   http://localhost:5000
echo.
echo ============================================================================
echo.

set /p STARTIT=Start MTF Scanner now? [Y/N]: 
if /i "%STARTIT%"=="Y" (
    call start_mtf.bat
)

pause
