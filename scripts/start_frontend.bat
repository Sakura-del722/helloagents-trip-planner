@echo off
cd /d "%~dp0..\frontend"

if not exist "node_modules" (
    echo [ERROR] node_modules not found, please run npm install first
    pause
    exit /b 1
)

set VITE_API_BASE_URL=http://127.0.0.1:8010/api

echo [INFO] Starting frontend on http://127.0.0.1:5174
npx vite --host 127.0.0.1 --port 5174 --strictPort

pause
