@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m backend.admin
if errorlevel 1 exit /b 1
start "" /min cmd /c "timeout /t 2 >nul & start http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
