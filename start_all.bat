@echo off
echo ============================================
echo   ScriptCare - Starting Services
echo ============================================
echo.

:: ── Kill any old processes on ports 8000 and 5173 ──
echo [1/3] Cleaning up stale processes...
for /f "tokens=5" %%P in ('netstat -a -n -o 2^>nul ^| findstr :8000 ^| findstr LISTENING') do (
    echo   Killing old backend PID %%P on port 8000...
    taskkill /F /PID %%P >nul 2>&1
)
for /f "tokens=5" %%P in ('netstat -a -n -o 2^>nul ^| findstr :5173 ^| findstr LISTENING') do (
    echo   Killing old frontend PID %%P on port 5173...
    taskkill /F /PID %%P >nul 2>&1
)

:: Brief pause to let OS release the ports
timeout /t 2 /nobreak >nul

echo   Done.
echo.

:: ── Start Backend ──
echo [2/3] Starting ScriptCare Backend (FastAPI on port 8000)...
start "ScriptCare Backend" cmd /k "cd /d "%~dp0" && call venv\Scripts\activate.bat && python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000"

:: ── Start Frontend ──
echo [3/3] Starting ScriptCare Frontend (Vite on port 5173)...
start "ScriptCare Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo ============================================
echo   Both services are starting up!
echo   - Backend API: http://127.0.0.1:8000
echo   - Frontend UI: http://localhost:5173
echo ============================================
echo.
echo Keep the two new console windows open to keep the servers running.
pause