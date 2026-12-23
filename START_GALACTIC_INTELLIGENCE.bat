@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
    py -3 app.py
    if errorlevel 1 pause
    exit /b
)
where python >nul 2>&1
if not errorlevel 1 (
    python app.py
    if errorlevel 1 pause
    exit /b
)
echo Python 3.10 or newer is required. Install from https://www.python.org/downloads/windows/ and try again.
pause
