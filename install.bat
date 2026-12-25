@echo off
cd /d "%~dp0"
title PearMind
if not exist "%~dp0jarvis\__main__.py" (
  echo Please extract the whole archive to a folder first, then run install.bat from it.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
set CODE=%ERRORLEVEL%
echo.
pause
exit /b %CODE%
