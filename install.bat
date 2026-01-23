@echo off
REM MTF CRYPTO SCANNER v4.1 - Installation Script (Windows)
REM ==========================================================

echo ======================================================================
echo MTF CRYPTO SCANNER v4.1 - Installation
echo ======================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo X Python is not installed!
    echo Please install Python 3.8 or higher from https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo + Python found
python --version
echo.

REM Check if pip is installed
pip --version >nul 2>&1
if errorlevel 1 (
    echo X pip is not installed!
    echo Please reinstall Python with pip included
    pause
    exit /b 1
)

echo + pip found
pip --version
echo.

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
call venv\Scripts\activate.bat
echo + Virtual environment activated
echo.

echo Installing required packages...
echo.

REM Upgrade pip
pip install --upgrade pip

REM Install dependencies
echo Installing Flask and Flask-CORS...
pip install flask flask-cors

echo Installing CCXT (crypto exchange library)...
pip install ccxt

echo Installing pandas and numpy...
pip install pandas numpy

echo Installing scipy (for signal processing)...
pip install scipy

echo Installing vaderSentiment (sentiment analysis)...
pip install vaderSentiment

echo Installing feedparser (RSS feeds)...
pip install feedparser

echo Installing termcolor (colored terminal output)...
pip install termcolor

echo.
echo Installing optional packages...
pip install requests python-dotenv

echo.
echo ======================================================================
echo + Installation Complete!
echo ======================================================================
echo.
echo All dependencies have been installed successfully.
echo.
echo Next steps:
echo   1. Double-click start_scanner.bat to start the scanner
echo   2. Your browser will open automatically to http://localhost:8000
echo.
echo ======================================================================
pause
