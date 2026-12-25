@echo off
title MachineGuard - Predictive Maintenance System
color 0A

echo.
echo  ============================================
echo   MachineGuard - AI Predictive Maintenance
echo  ============================================
echo.

:: Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

:: Check if npm is available
call npm --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] npm not found. Please install Node.js 18+
    pause
    exit /b 1
)

:: Install backend dependencies if needed
echo [1/4] Checking backend dependencies...
cd /d "%~dp0backend"
pip install --only-binary :all: -q -r requirements.txt 2>nul
if %errorlevel% neq 0 (
    pip install --only-binary :all: -q fastapi uvicorn[standard] pyserial sqlalchemy[asyncio] aiosqlite httpx pydantic python-dotenv
)
echo       Done.

:: Install frontend dependencies if needed
echo [2/4] Checking frontend dependencies...
cd /d "%~dp0frontend"
if not exist "node_modules" (
    echo       Installing npm packages...
    call npm install
)
echo       Done.

echo.
echo [3/4] Starting Backend  (http://localhost:8000)
echo [4/4] Starting Frontend (http://localhost:5173)
echo.
echo  Press Ctrl+C in this window to stop all servers.
echo  ============================================
echo.

:: Start backend in a new window
start "MachineGuard Backend" cmd /k "cd /d %~dp0backend && python main.py"

:: Small delay to let backend start first
timeout /t 3 /nobreak >nul

:: Start frontend in a new window
start "MachineGuard Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

:: Wait a moment then open the browser
timeout /t 5 /nobreak >nul
start http://localhost:5173

echo  Both servers are running!
echo  Backend:  http://localhost:8000
echo  Frontend: http://localhost:5173
echo.
echo  Close the server windows or press any key here to exit this launcher.
pause >nul
