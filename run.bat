@echo off
echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║   HPEA — Hyper-Parallel Expert Aggregation          ║
echo  ║   Starting application...                           ║
echo  ╚══════════════════════════════════════════════════════╝
echo.

:: Check venv exists
if not exist "backend\venv" (
    echo [ERROR] Virtual environment not found. Please run setup.bat first.
    pause
    exit /b 1
)

:: Check node_modules exists
if not exist "frontend\node_modules" (
    echo [ERROR] Frontend dependencies not installed. Please run setup.bat first.
    pause
    exit /b 1
)

:: ── Start Backend (new window) ───────────────────────────────────────────────
echo [+] Starting FastAPI backend on http://localhost:8001 ...
start "HPEA Backend" cmd /k "cd /d %~dp0 && call backend\venv\Scripts\activate.bat && cd backend && python main.py"

:: Small delay for backend to initialize
timeout /t 3 /nobreak > nul

:: ── Start Frontend (new window) ──────────────────────────────────────────────
echo [+] Starting React frontend on http://localhost:5173 ...
start "HPEA Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

:: Delay then open browser
timeout /t 5 /nobreak > nul
echo [+] Opening browser...
start http://localhost:5173

echo.
echo  ✅ HPEA is running!
echo.
echo  Backend  → http://localhost:8001
echo  Frontend → http://localhost:5173
echo  API Docs → http://localhost:8001/docs
echo.
echo  Close this window or press Ctrl+C to stop.
echo.
