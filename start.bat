@echo off
echo ╔══════════════════════════════════════════════════════════╗
echo ║     AI Escalation System - Starting Server               ║
echo ║     Admin: prakash / prakash                             ║
echo ╚══════════════════════════════════════════════════════════╝
echo.
echo [1/3] Checking Python environment...
python --version
echo.
echo [2/3] Installing dependencies...
pip install -r api/requirements.txt --quiet
echo.
echo [3/3] Starting AI Escalation Server...
echo.
echo   >> Dashboard:   http://localhost:8000
echo   >> Chat:        http://localhost:8000/chat
echo   >> Admin:       http://localhost:8000/admin (prakash/prakash)
echo   >> Demo:        http://localhost:8000/demo
echo   >> Analytics:   http://localhost:8000/analytics
echo   >> API Docs:    http://localhost:8000/api/docs
echo.
echo Launching Web Browser...
start http://localhost:8000
python -m uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload


