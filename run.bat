@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -c "" >nul 2>nul
if errorlevel 1 (
  echo PearMind is not installed here yet, or its Python was removed. Run install.bat.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m jarvis %*
