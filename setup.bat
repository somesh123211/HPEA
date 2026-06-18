@echo off
echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║   HPEA — Hyper-Parallel Expert Aggregation          ║
echo  ║   Setup Script                                       ║
echo  ╚══════════════════════════════════════════════════════╝
echo.

:: ── Check Python ──────────────────────────────────────────────────────────────
echo [1/5] Checking Python...
python --version 2>NUL
if %errorlevel% NEQ 0 (
    echo [ERROR] Python not found. Please install Python 3.10+ from https://python.org
    pause
    exit /b 1
)
echo       Python found.

:: ── Create Virtual Environment ────────────────────────────────────────────────
echo.
echo [2/5] Creating Python virtual environment...
if not exist "backend\venv" (
    python -m venv backend\venv
    echo       Virtual environment created.
) else (
    echo       Virtual environment already exists, skipping.
)

:: ── Install Python Dependencies ───────────────────────────────────────────────
echo.
echo [3/5] Installing Python dependencies...
echo       This may take a few minutes on first run...
call backend\venv\Scripts\activate.bat
pip install --upgrade pip --quiet
pip install -r backend\requirements.txt
if %errorlevel% NEQ 0 (
    echo [ERROR] Failed to install Python dependencies.
    pause
    exit /b 1
)
echo       Python dependencies installed.

:: ── Check Node.js ─────────────────────────────────────────────────────────────
echo.
echo [4/5] Checking Node.js...
node --version 2>NUL
if %errorlevel% NEQ 0 (
    echo [ERROR] Node.js not found. Please install from https://nodejs.org
    pause
    exit /b 1
)
echo       Node.js found.

:: ── Install Frontend Dependencies ─────────────────────────────────────────────
echo.
echo [5/5] Installing frontend dependencies...
cd frontend
call npm install
if %errorlevel% NEQ 0 (
    echo [ERROR] Failed to install frontend dependencies.
    cd ..
    pause
    exit /b 1
)
cd ..
echo       Frontend dependencies installed.

:: ── Create .env file ──────────────────────────────────────────────────────────
if not exist "backend\.env" (
    echo.
    echo Creating default .env file...
    (
        echo # HPEA Configuration
        echo # Set mode: demo ^| phi3_mini ^| mixtral_4bit
        echo HPEA_MODE=demo
        echo.
        echo # HuggingFace token (required for gated models like Mixtral)
        echo # HUGGINGFACE_TOKEN=hf_your_token_here
    ) > backend\.env
    echo       Default .env created (demo mode).
)

echo.
echo  ✅ Setup complete!
echo.
echo  Next steps:
echo    1. Edit backend\.env to set HPEA_MODE (demo/phi3_mini/mixtral_4bit)
echo    2. Run: run.bat
echo    3. Open: http://localhost:5173
echo.
pause
