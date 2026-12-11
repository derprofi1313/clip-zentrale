@echo off
chcp 65001 >nul
title Clip-Zentrale
cd /d "%~dp0"
if not exist "ViralCutter\.venv\Scripts\python.exe" (
  echo Noch nicht installiert - bitte zuerst install.bat ausfuehren.
  pause
  exit /b 1
)
echo Starte Clip-Zentrale ... der Browser oeffnet sich gleich.
"ViralCutter\.venv\Scripts\python.exe" "control_center\server.py" %*
echo.
pause
