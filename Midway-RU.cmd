@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 scripts\gui.py
    if not errorlevel 1 exit /b 0
)
python scripts\gui.py
if errorlevel 1 (
    echo.
    echo Unable to launch Midway RU. Python 3.11 or 3.12 with Tkinter is required.
    pause
)
