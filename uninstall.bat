@echo off
REM ============================================================================
REM MTF Crypto Scanner v3 - Uninstaller
REM Removes shortcuts and autostart entries
REM ============================================================================

echo.
echo ========================================================================
echo    MTF SCANNER v3 - UNINSTALLER
echo ========================================================================
echo.
echo This will remove:
echo   - Desktop shortcut
echo   - Startup folder shortcut (autostart)
echo   - Start menu entries
echo.
echo NOTE: This will NOT remove:
echo   - Python packages
echo   - Scanner files
echo   - Your data or settings
echo.
set /p confirm="Continue with uninstall? (y/n): "

if /i not "%confirm%"=="y" (
    echo.
    echo Uninstall cancelled.
    pause
    exit /b 0
)

echo.
echo Removing shortcuts...

REM Remove desktop shortcut
set "DESKTOP=%USERPROFILE%\Desktop"
if exist "%DESKTOP%\MTF Scanner v3.lnk" (
    del "%DESKTOP%\MTF Scanner v3.lnk"
    echo [OK] Removed desktop shortcut
) else (
    echo [--] Desktop shortcut not found
)

REM Remove startup shortcut
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
if exist "%STARTUP%\MTF Scanner v3.lnk" (
    del "%STARTUP%\MTF Scanner v3.lnk"
    echo [OK] Removed autostart entry
) else (
    echo [--] Autostart entry not found
)

REM Remove local start script
if exist "start_scanner.bat" (
    echo [INFO] start_scanner.bat will remain (used by installer)
)

echo.
echo ========================================================================
echo    UNINSTALL COMPLETE
echo ========================================================================
echo.
echo Shortcuts and autostart entries have been removed.
echo.
echo Scanner files remain in: %CD%
echo.
echo To completely remove the scanner:
echo   1. Manually delete this folder
echo   2. Optionally uninstall Python packages:
echo      pip uninstall pywebview ccxt pandas numpy
echo.
pause
