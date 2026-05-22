@echo off
cd /d "%~dp0..\backend"

if not exist ".venv" (
    echo [ERROR] .venv not found, please create venv first:
    echo   python -m venv .venv
    echo   .venv\Scripts\activate
    echo   pip install -r requirements.txt
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat

echo [INFO] Starting backend on http://127.0.0.1:8010
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8010

pause
