@echo off
REM MTF CRYPTO SCANNER v4.1 - Start Script (Windows)
REM ==================================================

echo ======================================================================
echo MTF CRYPTO SCANNER v4.1
echo ======================================================================
echo.

REM Activate virtual environment if it exists
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
    echo + Virtual environment activated
) else (
    echo ! No virtual environment found, using system Python
)

echo.
echo Starting MTF Scanner Server...
echo.
echo Server will be available at: http://localhost:8000
echo.
echo Press Ctrl+C to stop the server
echo.
echo ======================================================================
echo.

REM Start browser after 3 seconds
start /b timeout /t 3 /nobreak >nul && start http://localhost:8000

REM Start the server
python scanner_server.py

pause
