@echo off
echo Starting Screen Detection System (Today Tracking Mode)...
echo.

set PYTHON_EXE=D:\anaconda\envs\screen-tracker\python.exe

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python environment not found: %PYTHON_EXE%
    echo Please ensure the screen-tracker conda environment is properly installed.
    pause
    exit /b 1
)

echo [1/2] Starting Daemon (--cycle 5)...
start "ScreenTracker Daemon" "%PYTHON_EXE%" src\daemon.py --cycle 5

echo [2/2] Starting MCP Server (UI/API)...
start "ScreenTracker MCP Server" "%PYTHON_EXE%" src\mcp_server.py

echo.
echo All services started successfully!
echo Hint: To completely stop tracking, manually close the two new command prompt windows.
echo.
pause
