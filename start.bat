@echo off
chcp 65001 >nul
title Screen Tracker
echo ╔══════════════════════════════════════════════╗
echo ║          Screen Tracker · 屏幕检测系统       ║
echo ╚══════════════════════════════════════════════╝
echo.

:: Try common Python paths
set PYTHON=
if exist "D:\anaconda\envs\screen-tracker\python.exe" set PYTHON=D:\anaconda\envs\screen-tracker\python.exe
if exist "C:\Users\%USERNAME%\anaconda3\envs\screen-tracker\python.exe" set PYTHON=C:\Users\%USERNAME%\anaconda3\envs\screen-tracker\python.exe
if exist "C:\Users\%USERNAME%\miniconda3\envs\screen-tracker\python.exe" set PYTHON=C:\Users\%USERNAME%\miniconda3\envs\screen-tracker\python.exe

:: If not found, try python command in PATH
if "%PYTHON%"=="" (
    where python >nul 2>nul
    if not errorlevel 1 (
        python -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)" >nul 2>nul
        if not errorlevel 1 set PYTHON=python
    )
)

if "%PYTHON%"=="" (
    echo [ERROR] Python 3.11+ not found.
    echo.
    echo Please install Anaconda/Miniconda, then run:
    echo   conda create -n screen-tracker python=3.11
    echo   conda activate screen-tracker
    echo   pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

echo [1/3] Installing/checking dependencies...
"%PYTHON%" -m pip install -r requirements.txt --quiet

echo [2/3] Starting Collection Daemon (runs every 10 min)...
start "ScreenTracker Daemon" "%PYTHON%" "%~dp0src\daemon.py" --cycle 10

echo [3/3] Starting Web UI Server...
start "ScreenTracker Server" "%PYTHON%" "%~dp0src\mcp_server.py"

echo.
echo ✅ Screen Tracker is running!
echo.
echo Open your browser to:  http://127.0.0.1:5000/ui/index.html
echo.
echo To stop: close the two "ScreenTracker" windows.
echo.
pause
