@echo off
title CarePilot AI - Multi-Agent Healthcare Launcher
echo ======================================================
echo   MULTI-AGENT AI HEALTHCARE ASSISTANCE SYSTEM
echo ======================================================
echo.
start "CarePilot AI Backend (FastAPI)" cmd /k "cd /d %~dp0 && .venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000"
start "CarePilot AI Frontend (Vite React)" cmd /k "cd /d %~dp0frontend && npm run dev"
echo Backend:  http://localhost:8000/docs
echo Frontend: http://localhost:5173
echo.
pause
